'use strict';
const $ = selector => document.querySelector(selector);
const page = document.body.dataset.page;
const connection = navigator.connection;
const lean = Boolean(connection?.saveData || /2g|3g/.test(connection?.effectiveType || '') ||
    connection?.downlink < 1.5 || navigator.deviceMemory <= 2 || navigator.hardwareConcurrency <= 4);
if (lean) document.documentElement.classList.add('lightweight');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const lazy = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const img = entry.target;
        lazy.unobserve(img);
        if (img.isConnected) img.src = img.dataset.src;
    }
}, {rootMargin: lean ? '30px' : '160px'}) : null;
function clearGrid(grid) {
    if (lazy) grid.querySelectorAll('img').forEach(img => lazy.unobserve(img));
    grid.replaceChildren();
}
const keys = Object.keys(catalog);
const params = new URLSearchParams(location.search);
const media = (key, small = false) => 'media/' + key + (small ? '-s.webp' : key.startsWith('v') ? '.mp4' : '.webp');
const element = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
};
const menu = $('#menu');
function toggleMenu(open) {
    menu.setAttribute('aria-expanded', String(open));
    $('#nav').classList.toggle('open', open);
}
menu.onclick = () => toggleMenu(!$('#nav').classList.contains('open'));
document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && $('#nav').classList.contains('open')) {
        toggleMenu(false);
        menu.focus();
    }
});
function thumbnail(key, alt, small = true) {
    const image = new Image();
    image.loading = 'lazy';
    image.decoding = 'async';
    image.alt = alt;
    image.onerror = () => {
        image.onerror = null;
        if (small && key.startsWith('p')) image.src = media(key);
        else image.replaceWith(element('span','Preview unavailable','missing'));
    };
    image.onload = () => image.classList.add('ready');
    if (lazy) {
        image.dataset.src = media(key,small);
        lazy.observe(image);
    } else image.src = media(key,small);
    return image;
}
function cards(ids) {
    const grid = $('.cards');
    clearGrid(grid);
    for (const id of ids) {
        const item = catalog[id];
        const card = element('a', '', 'card');
        card.href = 'project.html?id=' + encodeURIComponent(id);
        const frame = element('div', '', 'frame');
        frame.append(thumbnail(item.cover, item.title));
        const title = element('div', '', 'row');
        const arrow = element('span','↗','diagonal');
        arrow.setAttribute('aria-hidden','true');
        title.append(element('h3', item.title), arrow);
        const stats = item.count + (item.count === 1 ? ' design' : ' designs') +
            (item.clips ? ' · ' + item.clips + (item.clips === 1 ? ' video' : ' videos') : '');
        card.append(frame, title, element('p',stats,'stats'));
        grid.append(card);
    }
}
function filters(names, select) {
    const controls = $('#groups');
    names.forEach((name,i) => {
        const button = element('button', name);
        button.setAttribute('aria-pressed', String(i === 0));
        button.onclick = () => {
            for (const btn of controls.children) btn.setAttribute('aria-pressed', String(btn === button));
            select(name);
        };
        controls.append(button);
    });
}
function home() {
    cards(keys.slice(0,8));
    const slides = [
        ['pdd52f59e6bf744','kitchen','Walnut kitchen cabinetry and island'],
        ['pbcea2eff2c8eae','sofa-set','Olive seating with arched bookshelves'],
        ['p4850d0d215e88c','bed','Wooden bed against an olive panel wall']
    ];
    const hero = $('.hero'), slider = $('.slider'), toggle = $('.rotation');
    const desktop = matchMedia('(min-width: 960px) and (pointer: fine)');
    let index = 0, request = 0, visible = true, timer, paused = false;
    function schedule() {
        clearTimeout(timer);
        toggle.hidden = lean || reduced.matches || !desktop.matches;
        toggle.setAttribute('aria-label',paused ? 'Play slideshow' : 'Pause slideshow');
        toggle.querySelector('path').setAttribute('d',paused ? 'M8 5l10 7-10 7Z' : 'M9 5v14M15 5v14');
        if (!toggle.hidden && visible && !document.hidden && !paused)
            timer = setTimeout(() => change(1,false), 7500);
    }
    function change(step,manual=true) {
        if (manual) paused = true;
        clearTimeout(timer);
        const version = ++request;
        const next = (index+step+slides.length)%slides.length;
        const [key,id,title] = slides[next];
        const incoming = new Image();
        incoming.className = 'scene';
        incoming.alt = title;
        incoming.decoding = 'async';
        incoming.onload = () => {
            incoming.onload = null;
            if (version !== request) return;
            if (!manual && (paused || !visible || document.hidden || toggle.hidden)) return;
            const old = $('.scenery');
            const picture = element('picture','','scenery');
            picture.append(incoming);
            old.after(picture);
            old.classList.remove('scenery');
            old.setAttribute('aria-hidden','true');
            if (!lean && !reduced.matches && incoming.animate) {
                const fade = incoming.animate([{opacity:0},{opacity:1}],{duration:480,easing:'ease-out'});
                fade.finished.then(() => old.remove(),() => old.remove());
            } else old.remove();
            index = next;
            $('#count').textContent = '0' + (index+1);
            $('.feature').href = 'project.html?id=' + id;
            $('.feature').textContent = catalog[id].title;
            slider.dataset.slide = index;
            schedule();
        };
        incoming.onerror = () => { if (version === request) { paused = true; schedule(); } };
        incoming.src = media(key,lean || innerWidth<=580);
    }
    $('.next').onclick = () => change(1);
    $('.back').onclick = () => change(-1);
    toggle.onclick = () => {paused = !paused; schedule();};
    hero.addEventListener('focusin',e => {
        if (!toggle.contains(e.target)) {paused = true; schedule();}
    });
    let origin;
    hero.addEventListener('touchstart',e => {
        origin = e.touches.length === 1 && !e.target.closest('a,button') ? e.touches[0] : null;
    },{passive:true});
    hero.addEventListener('touchend',e => {
        if (!origin || e.touches.length) return;
        const stop = e.changedTouches[0];
        const dx = origin.clientX-stop.clientX;
        if (Math.abs(dx)>55 && Math.abs(dx)>Math.abs(origin.clientY-stop.clientY)*1.6)
            change(Math.sign(dx));
        origin = null;
    },{passive:true});
    if ('IntersectionObserver' in window) new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        schedule();
    }).observe(hero);
    document.addEventListener('visibilitychange',schedule);
    desktop.addEventListener?.('change',schedule);
    reduced.addEventListener?.('change',schedule);
    schedule();
}
function collections() {
    let group = 'All';
    const search = $('input');
    function render() {
        const query = search.value.trim().toLowerCase();
        const matches = keys.filter(id => {
            const {title, group:kind} = catalog[id];
            return (group === 'All' || group === kind) &&
                (title + ' ' + id.replaceAll('-', ' ') + ' ' + kind).toLowerCase().includes(query);
        });
        cards(matches);
        $('#empty').textContent = matches.length ? '' : 'No matches. Try a different category or search term.';
    }
    filters(['All',...new Set(keys.map(id => catalog[id].group))], value => {group = value;render();});
    search.oninput = render;
    render();
}
function gallery() {
    const id = params.get('id');
    const videosOnly = id === 'videos';
    if (!videosOnly && !keys.includes(id)) {
        $('h1').textContent = 'Collection unavailable';
        return;
    }
    const photo = key => key.startsWith('p');
    const albums = new Map();
    const groups = {All:[]};
    const title = videosOnly ? 'Videos' : catalog[id].title;
    if (videosOnly) {
        $('#nav [aria-current]')?.removeAttribute('aria-current');
        $('#video-link').setAttribute('aria-current','page');
        const sets = [];
        for (const category of keys) {
            const album = catalog[category];
            const clips = album.items.filter(key => !photo(key));
            if (!clips.length) continue;
            groups[album.title] = clips;
            sets.push(clips);
            for (const key of clips) albums.set(key,album.title);
        }
        // Show different collections in the first screen of the video library.
        for (let i=0; sets.some(clips => i<clips.length); i++) {
            for (const clips of sets) if (clips[i]) groups.All.push(clips[i]);
        }
    } else {
        const album = catalog[id];
        const photos = album.items.filter(photo);
        const clips = album.items.filter(key => !photo(key));
        if (clips.length && photos.length) {
            groups.Photos = photos;
            groups.Videos = clips;
            let v=0;
            photos.forEach((key,i)=>{
                groups.All.push(key);
                if (i%4===1 && v<clips.length) groups.All.push(clips[v++]);
            });
            groups.All.push(...clips.slice(v));
        } else groups.All = album.items;
        Object.assign(groups,album.groups);
    }
    document.title = title + ' | Madni Wooden Legacy';
    $('h1').textContent = title;
    const dialog = $('dialog');
    const grid = $('#gallery');
    let current = 0, loaded = 0, list = groups.All;
    const design = key => (albums.get(key) || title) + ' · ' + key.slice(1,7).toUpperCase();
    function batch() {
        const end = Math.min(loaded + (lean ? 10 : 24), list.length);
        for (; loaded<end; loaded++) {
            const index = loaded, key = list[index];
            const tile = element('button','','tile');
            tile.setAttribute('aria-label', (photo(key) ? 'Open ' : 'Play ') + design(key));
            tile.append(thumbnail(key,design(key)));
            if (!photo(key)) tile.append(element('span','▶ ' + (albums.get(key) || 'Video'),'play'));
            tile.onclick = () => show(index);
            grid.append(tile);
        }
        $('#more').hidden = loaded >= list.length;
        $('#more').textContent = 'Show more designs (' + (list.length-loaded) + ' remaining)';
    }
    function render(group) {
        list = groups[group];
        grid.classList.toggle('clips', list.length>0 && list.every(key=>!photo(key)));
        loaded = 0;
        clearGrid(grid);
        const unit = grid.classList.contains('clips') ? 'video' : 'design';
        $('#total').textContent = list.length + ' ' + unit + (list.length === 1 ? '' : 's');
        batch();
    }
    function stop() {
        const v = $('video');
        if (v) {v.pause();v.removeAttribute('src');v.load();}
        $('#preview').replaceChildren();
    }
    function show(index,play=true) {
        current = (index+list.length)%list.length;
        const key = list[current];
        stop();
        const node = element(photo(key) ? 'img' : 'video');
        if (!photo(key)) {
            node.controls = true;
            node.preload = 'none';
            node.setAttribute('aria-label',design(key));
            node.playsInline = true;
            node.poster = media(key,true);
        } else {
            node.alt = design(key);
            const preview = element('img','','quick-view');
            preview.alt = '';
            preview.src = media(key,true);
            $('#preview').append(preview);
            node.onload = () => preview.remove();
        }
        node.onerror = () => {
            if (node.isConnected) $('#preview').replaceChildren(element('p','This file is unavailable. Try another design.'));
        };
        node.src = media(key);
        $('#preview').append(node);
        $('#code').textContent = design(key);
        $('#counter').textContent = (current+1) + ' of ' + list.length;
        const url = new URL(location.href);
        url.searchParams.set('design', key);
        const message = 'Hello Muhammad Abbas, can I get a quote for ' + design(key) + '?' +
            (location.protocol === 'https:' ? '\n' + url.href : '');
        $('#ask').href = 'https://wa.me/923004339143?text=' + encodeURIComponent(message);
        if (!dialog.open) dialog.showModal();
        if (!photo(key) && play) node.play().catch(() => {});
    }
    $('.close').onclick = () => dialog.close();
    dialog.onclose = () => {if (!dialog.open) stop();};
    dialog.onclick = e => {if (e.target === dialog) {stop(); dialog.close();}};
    $('.next').onclick = () => show(current+1);
    $('.back').onclick = () => show(current-1);
    dialog.onkeydown = e => {
        if (e.target.tagName === 'VIDEO') return;
        if (e.key === 'ArrowLeft') show(current-1);
        if (e.key === 'ArrowRight') show(current+1);
    };
    let x;
    dialog.ontouchstart = e => {x = e.target.tagName === 'IMG' ? e.touches[0].clientX : null;};
    dialog.ontouchend = e => {
        if (x === null || e.touches.length) return;
        const diff = x-e.changedTouches[0].clientX;
        if (Math.abs(diff)>65) show(current + Math.sign(diff));
        x = null;
    };
    $('#more').onclick = batch;
    if (Object.keys(groups).length > 1) filters(Object.keys(groups),render);
    render('All');
    const start = list.indexOf(params.get('design'));
    if (start !== -1) show(start,false);
}
function contact() {
    for (const id of keys) $('#category').append(element('option',catalog[id].title));
    const field = $('#details');
    field.oninput = () => field.setCustomValidity('');
    $('#quote').onsubmit = event => {
        event.preventDefault();
        if (!field.value.trim()) {
            field.setCustomValidity('Please add a few project details.');
            field.reportValidity();
            return;
        }
        const text = 'Hello Muhammad Abbas, my name is ' + $('#name').value.trim() +
            '. I am interested in ' + $('#category').value + '.\n' + field.value.trim();
        location.assign('https://wa.me/923004339143?text=' + encodeURIComponent(text));
    };
}
if (page === 'index') home();
if (page === 'collections') collections();
if (page === 'project') gallery();
if (page === 'contact') contact();
