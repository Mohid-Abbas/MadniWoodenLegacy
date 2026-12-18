"""Detect text on new submissions, trim outer bands or hold ambiguous designs."""
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import distribution
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from media_tools import run, video_input
from tag_check import locate_tag, already_tagged


class ReviewRequired(ValueError):
    """No safe crop could be established. Keep the submitted original private."""


@lru_cache(maxsize=1)
def detector():
    import onnxruntime as ort
    model = Path(__file__).parent/"runtime"/"ch_PP-OCRv4_det_infer.onnx"
    if not model.exists():
        package = distribution("rapidocr-onnxruntime")
        model = package.locate_file("rapidocr_onnxruntime/models/ch_PP-OCRv4_det_infer.onnx")
    if sha256(model.read_bytes()).hexdigest() != "d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9":
        raise RuntimeError("Unexpected text detection model. Reinstall the pinned dependency.")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(str(model),opts,providers=["CPUExecutionProvider"])


def text_boxes(im):
    """Return normalized bounds for likely text, without reading or logging its contents."""
    import numpy as np
    scale = 768/max(im.size)
    w,h = (max(32,32*round(n*scale/32)) for n in im.size)
    thumb = im.resize((w,h),Image.Resampling.BILINEAR)
    pixels = np.asarray(thumb,dtype=np.float32)[:,:,::-1]/127.5 - 1
    net = detector()
    probability = net.run(None,{net.get_inputs()[0].name:pixels.transpose(2,0,1)[None]})[0][0,0]
    # Group adjacent 4x4 cells. DB predicts the interior, so expand to cover the glyphs.
    grid = probability.reshape(h//4,4,w//4,4).max(axis=(1,3))
    active = set(zip(*np.where(grid > .3)))
    while active:
        stack = [active.pop()]
        block = []
        while stack:
            y,x = stack.pop()
            block.append((y,x))
            for j in range(y-1,y+2):
                for i in range(x-1,x+2):
                    if (j,i) in active:
                        active.remove((j,i))
                        stack.append((j,i))
        if len(block)<4 or max(grid[point] for point in block)<.68:
            continue
        ys,xs = zip(*block)
        l,t,r,b = min(xs)*4,min(ys)*4,(max(xs)+1)*4,(max(ys)+1)*4
        margin = max(6,round(min(b-t,r-l)*.95))
        yield (max(0,(l-margin)/w),max(0,(t-margin)/h),
               min(1,(r+margin)/w),min(1,(b+margin)/h))


def video_samples(path,folder):
    # Limit disk usage even on unusually long, low bitrate uploads.
    run("-xerror",*video_input(path),"-an","-vf",
        "fps=2,scale=768:768:force_original_aspect_ratio=decrease",
        "-frames:v","361","-q:v","3",folder/"frame-%04d.jpg")
    samples = sorted(folder.glob("frame-*.jpg"))
    if len(samples)>360:
        raise ReviewRequired("Clip exceeds the three-minute automatic review limit")
    # The first frame is checked separately. Include the final frame even on short clips.
    last = folder/"tail.jpg"
    run("-xerror","-sseof","-1",*video_input(path),"-an","-vf",
        "scale=768:768:force_original_aspect_ratio=decrease","-q:v","3","-update","1",last)
    if not last.is_file():
        raise ReviewRequired("Could not check the last frame")
    for sample in [*samples,last]:
        with Image.open(sample) as im:
            yield im.convert("RGB")


def crop_for(boxes,size):
    # Each box must fit wholly within an edge band. Never erase pixels within a product.
    bands = [0,0,0,0]
    for l,t,r,b in boxes:
        depths = (r,b,1-l,1-t)
        side = min(range(4),key=depths.__getitem__)
        bands[side] = max(bands[side],ceil(depths[side]*100))
    left,top,right,bottom = bands
    keep_w,keep_h = (100-left-right)/100,(100-top-bottom)/100
    if max(bands)>18 or keep_w*keep_h<.80 or min(keep_w*size[0],keep_h*size[1])<120:
        raise ReviewRequired("Label overlaps the design or moves outside the edge band")
    return tuple(bands)


def plan(im,video=None):
    found = locate_tag(im)
    tag = found[0] if found and found[1] else None
    if tag and video:
        try:
            already_tagged(im,video)
        except ValueError as e:
            raise ReviewRequired("Existing video label is inconsistent") from e
    w,h = im.size
    if tag:
        l,t,r,b = tag
        badge = (l/w,t/h,r/w,b/h)
    regions = set()
    if found and not tag:
        x,y,r,b = found[0]
        regions.add((x/w,y/h,r/w,b/h))
    def inspect(frame):
        for box in text_boxes(frame):
            if tag:
                x,y,end_x,end_y = box
                if (badge[0]-.025 <= (x+end_x)/2 <= badge[2]+.025 and
                    badge[1]-.025 <= (y+end_y)/2 <= badge[3]+.025 and
                    end_x-x <= badge[2]-badge[0]+.1):
                    continue
            regions.add(box)
    inspect(im)
    if video:
        with TemporaryDirectory() as folder:
            for frame in video_samples(video,Path(folder)):
                inspect(frame)
    crop = crop_for(regions,im.size)
    if tag and any(crop):
        # A crop may clip or resize an existing mark. Remove it with the other
        # edge text and apply one fresh contact tag on the new composition.
        crop = crop_for([*regions,badge],im.size)
    return crop, bool(tag and not any(crop))
