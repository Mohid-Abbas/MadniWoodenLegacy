"""Madni Wooden Legacy - local photo and video manager."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import webbrowser
from PIL import ImageTk, Image
from media_tools import ROOT, NAME, PHONE, STYLES, PHOTOS, VIDEOS, load_catalog, process, prepare, source

PAPER, INK, GOLD = "#faf7f1", "#37261b", "#efd09d"


class Studio:
    def __init__(self, root):
        self.root = root
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.jobs = []
        self.album = load_catalog()
        self.ids = list(self.album)
        self.frame = None
        self.errors = []
        self.busy = False
        root.title("Madni Wooden Legacy   /   Photo & video studio")
        root.geometry("960x680")
        root.minsize(820,620)
        root.configure(bg=PAPER)
        root.option_add("*Font", "{Segoe UI} 11")
        root.protocol("WM_DELETE_WINDOW",self.close)
        panel = tk.Frame(root,bg=PAPER,padx=22,pady=16)
        panel.pack(side="left",fill="y")
        view = tk.Frame(root,bg=INK,padx=12,pady=12)
        view.pack(side="right",expand=True,fill="both")
        def label(text):
            tk.Label(panel,text=text,bg=PAPER,fg=INK).pack(anchor="w",pady=(9,3))
        def button(parent,title,action,primary=False):
            b = tk.Button(parent,text=title,command=action,relief="flat",cursor="hand2",
                          bg=INK if primary else GOLD,fg="white" if primary else INK,pady=5)
            b.pack(fill="x",pady=4)
            return b
        tk.Label(panel,text="Madni Wooden Legacy",font=("Georgia",18),fg=INK,bg=PAPER).pack(anchor="w")
        label(f"{NAME}   ·   {PHONE}")
        button(panel,"1   Choose photos or videos",self.choose,True)
        self.list = tk.Listbox(panel,width=34,height=4,exportselection=False,selectbackground=INK)
        self.list.pack(fill="x")
        self.list.bind("<<ListboxSelect>>",lambda e:self.select())
        label("2   Choose a collection")
        self.category = ttk.Combobox(panel,state="readonly",values=[v["title"] for v in self.album.values()])
        self.category.current(0)
        self.category.pack(fill="x")
        label("3   Tag design and corner")
        tags = tk.Frame(panel,bg=PAPER)
        tags.pack(fill="x")
        self.design = ttk.Combobox(tags,width=16,state="readonly",values=STYLES)
        self.design.current(0)
        self.design.pack(side="left",expand=True,fill="x",padx=(0,6))
        self.design.bind("<<ComboboxSelected>>",lambda e:self.update())
        self.position = ttk.Combobox(tags,width=13,state="readonly",values=["Automatic","Bottom right","Bottom left","Top right","Top left"])
        self.position.current(0)
        self.position.pack(fill="x")
        self.position.bind("<<ComboboxSelected>>",lambda e:self.update())
        label("Trim edges (%) · current file only")
        crop = tk.Frame(panel,bg=PAPER)
        crop.pack(fill="x")
        self.trim=[]
        for i,name in enumerate(("Left","Top","Right","Bottom")):
            tk.Label(crop,text=name,bg=PAPER,fg=INK).grid(row=0,column=i)
            var=tk.StringVar(value="0")
            self.trim.append(var)
            box=ttk.Spinbox(crop,width=5,textvariable=var,from_=0,to=45,command=self.update)
            box.grid(row=1,column=i,padx=4)
            box.bind("<KeyRelease>",lambda e:self.update())
        self.add=button(panel,"Add to local website",lambda:self.save(False),True)
        self.save_as=button(panel,"Save tagged copies only",lambda:self.save(True))
        button(panel,"Open website",self.open_site)
        self.status=tk.StringVar(value="Choose one or several original files.")
        tk.Label(view,textvariable=self.status,bg=INK,fg=GOLD,wraplength=410).pack(pady=10)
        self.preview=tk.Label(view,text="Preview",bg=INK,fg=PAPER,font=("Georgia",22))
        self.preview.pack(expand=True,fill="both")
        self.sample=button(view,"Check another video frame (+2 seconds)",self.advance)
        self.sample.config(state="disabled")
        tk.Label(view,text="The website updates on this PC. Publish separately to go live.",
                 wraplength=410,bg=INK,fg=PAPER).pack(pady=5)

    def close(self):
        if self.busy:
            return messagebox.showinfo("Processing","Please wait for the current batch to finish.")
        self.pool.shutdown(wait=False)
        self.root.destroy()

    def choose(self):
        if self.busy:
            return
        paths=filedialog.askopenfilenames(title="Select originals",filetypes=[
            ("Photos and videos"," ".join("*"+ext for ext in sorted(PHOTOS | VIDEOS)))])
        if paths:
            self.jobs=[[Path(p),(0,0,0,0)] for p in paths]
            self.list.delete(0,"end")
            for p,_ in self.jobs:
                self.list.insert("end",p.name)
            self.list.selection_set(0)
            self.select()

    def select(self):
        if not self.list.curselection():
            return
        self.index=self.list.curselection()[0]
        path,crop=self.jobs[self.index]
        for box,n in zip(self.trim,crop):
            box.set(str(n))
        self.video=path.suffix.lower() in VIDEOS
        self.sample.config(state="normal" if self.video else "disabled")
        self.read(0)

    def advance(self):
        self.read(self.seconds+2)

    def read(self,seconds):
        self.seconds=seconds
        try:
            self.frame=source(self.jobs[self.index][0],seconds)
        except Exception as exc:
            if seconds:
                return self.read(0)
            self.frame=None
            self.preview.config(image="",text="No preview")
            self.status.set(str(exc))
            return
        self.update()

    def update(self):
        if self.frame is None or self.busy:
            return
        try:
            crop=tuple(int(v.get()) for v in self.trim)
            pos=self.position.get()
            if pos=="Automatic":
                pos="Top right" if self.video else "Bottom right"
            im,_,_=prepare(self.frame,self.video,crop,NAME,PHONE,pos,True,self.design.get())
            self.jobs[self.index][1]=crop
            im.thumbnail((max(310,self.preview.winfo_width()-10),max(350,self.preview.winfo_height()-10)),Image.Resampling.LANCZOS)
            self.photo=ImageTk.PhotoImage(im)
            self.preview.config(image=self.photo,text="")
            self.status.set(f"Preview   ·   {self.index+1} of {len(self.jobs)}   ·   {pos}" +
                            (f"   ·   {self.seconds}s" if self.video else ""))
            return True
        except ValueError as exc:
            self.status.set("Check crop values. "+str(exc))

    def open_site(self):
        webbrowser.open((ROOT/"project.html").as_uri()+"?id="+self.ids[self.category.current()])

    def save(self, copies):
        if self.busy or not self.jobs:
            return messagebox.showinfo("Select files","Choose photos or videos first.")
        if self.frame is not None and not self.update():
            return
        folder=None
        if copies:
            dest=filedialog.askdirectory(title="Choose a folder for your tagged copies")
            if not dest:
                return
            folder=Path(dest)
            if folder.resolve().is_relative_to(ROOT):
                return messagebox.showerror("Choose a private folder","Choose a folder outside the website.")
        self.busy=True
        self.add.config(state="disabled")
        self.save_as.config(state="disabled")
        self.errors=[]
        self.done=self.duplicates=0
        category=self.ids[self.category.current()]
        position=self.position.get()
        design=self.design.get()
        queue=list(self.jobs)
        def next_file():
            if not queue:
                self.busy=False
                self.add.config(state="normal")
                self.save_as.config(state="normal")
                msg=f"Saved {self.done}   ·   Already listed {self.duplicates}   ·   Failed {len(self.errors)}"
                self.status.set(msg)
                info=str(folder) if folder else "Open the website to check your collection."
                messagebox.showinfo("Finished",msg+"\n"+info+"\n"+"\n".join(self.errors[:5]))
                return
            path,crop=queue.pop(0)
            self.status.set("Saving "+path.name+" …")
            task=self.pool.submit(process,path,category,crop,position,folder,design)
            def check():
                if not task.done():
                    self.root.after(100,check)
                    return
                try:
                    if task.result():
                        self.done+=1
                    else:
                        self.duplicates+=1
                except Exception as exc:
                    self.errors.append(path.name+" – "+str(exc))
                next_file()
            check()
        next_file()


if __name__=="__main__":
    window=tk.Tk()
    Studio(window)
    window.mainloop()
