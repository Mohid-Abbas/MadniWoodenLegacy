'use strict';
const $ = selector => document.querySelector(selector);
const page = document.body.dataset.page;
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
    image.src = media(key, small);
    return image;
}
function cards(ids) {
    const grid = $('.cards');
    grid.replaceChildren();
    for (const id of ids) {
        const item = catalog[id];
        const card = element('a', '', 'card');
        card.href = 'project.html?id=' + encodeURIComponent(id);
        const frame = element('div', '', 'frame');
        frame.append(thumbnail(item.cover, item.title, false));
        const title = element('div', '', 'row');
        const arrow = element('span','↗','diagonal');
        arrow.setAttribute('aria-hidden','true');
        title.append(element('h3', item.title), arrow);
        card.append(frame, title);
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
    let index = 0;
    function change(step) {
        index = (index+step+slides.length)%slides.length;
        const [key,id,title] = slides[index];
        $('.scene').src = media(key);
        $('.scene').alt = title;
        $('#count').textContent = '0' + (index+1);
        $('.feature').href = 'project.html?id=' + id;
        $('.feature').textContent = catalog[id].title;
        $('.slider').dataset.slide = index;
    }
    $('.next').onclick = () => change(1);
    $('.back').onclick = () => change(-1);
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
        const end = Math.min(loaded + 24, list.length);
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
        grid.replaceChildren();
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
            node.preload = 'metadata';
            node.setAttribute('aria-label',design(key));
            node.playsInline = true;
            node.poster = media(key,true);
        } else node.alt = design(key);
        node.onerror = () => node.replaceWith(element('p','This file is unavailable. Try another design.'));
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
    dialog.onclose = stop;
    dialog.onclick = e => {if (e.target === dialog) dialog.close();};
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
