(() => {
    'use strict';

    const html = document.documentElement;
    const home = html.classList.contains('nt-home');
    const control = document.querySelector('.nt-motion-key');
    const preference = matchMedia('(prefers-reduced-motion: reduce)');
    let paused = false;

    // Autoplay silently on entry and suspend clips when they leave the viewport.
    const visible = new Set();
    const clips = document.querySelectorAll(home ? '.journey [data-clip]' : '.auth-sky');
    let graph;
    function syncScene() {
        const active = !paused && !document.hidden;
        for (const layer of clips) {
            let video = layer.querySelector('video');
            if (!active || !visible.has(layer)) {
                video?.pause();
                continue;
            }
            if (!video) {
                video = document.createElement('video');
                video.defaultMuted = video.muted = true;
                video.autoplay = video.loop = video.playsInline = true;
                video.setAttribute('playsinline', '');
                video.setAttribute('muted', '');
                video.poster = '/images/motion/' + layer.dataset.clip + '.jpg';
                video.src = '/images/motion/' + layer.dataset.clip + '.mp4';
                layer.append(video);
            }
            const speed = preference.matches ? .65 : 1;
            if (video.playbackRate !== speed) video.playbackRate = speed;
            if (video.paused) video.play().catch(() => { /* Leave the poster visible. */ });
        }
        if (graph) graph.setRunning(active && visible.has(graph.canvas));
    }

    function syncMotion() {
        html.classList.toggle('motion-off', paused);
        control.textContent = paused ? 'Resume background motion' : 'Pause background motion';
        syncScene();
    }

    control.hidden = false;
    control.addEventListener('click', () => {
        paused = !paused;
        syncMotion();
    });
    preference.addEventListener('change', syncScene);
    // Retry on user activation for browsers that restrict even muted video.
    document.addEventListener('pointerdown', syncScene, { once: true });
    document.addEventListener('keydown', syncScene, { once: true });
    window.addEventListener('pageshow', syncScene);
    document.addEventListener('visibilitychange', syncScene);
    const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (entry.intersectionRatio >= .01) visible.add(entry.target);
            else visible.delete(entry.target);
        }
        syncScene();
    }, { threshold: .01 });
    clips.forEach(layer => observer.observe(layer));
    syncMotion();
    if (!home) return;

    // Draw the two-line display lettering on a square grid without a remote font.
    // Each row is a five-bit mask. Preserve the semantic heading for screen readers.
    function typeset(line) {
        const letters = {
            S: [15, 16, 16, 14, 1, 1, 30],
            e: [0, 0, 14, 17, 31, 16, 15],
            b: [16, 16, 30, 17, 17, 17, 30],
            y: [0, 0, 17, 17, 17, 17, 15, 1, 30],
            o: [0, 0, 14, 17, 17, 17, 14],
            n: [0, 0, 30, 17, 17, 17, 17],
            d: [1, 1, 15, 17, 17, 17, 15],
            t: [8, 8, 30, 8, 8, 8, 6],
            h: [16, 16, 30, 17, 17, 17, 17],
            i: [4, 0, 12, 4, 4, 4, 14],
            v: [0, 0, 17, 17, 17, 10, 4],
            c: [0, 0, 15, 16, 16, 16, 15],
            '.': [0, 0, 0, 0, 0, 0, 16],
            ' ': []
        };
        let x = 0, path = '';
        for (const letter of line.textContent) {
            if (!letters[letter]) return false;
            letters[letter].forEach((mask, y) => {
                for (let i = 0; i < 5; i++) {
                    if (mask & (16 >> i)) path += 'M' + (x + i) + ' ' + y + 'h.88v.88h-.88z';
                }
            });
            x += letter === '.' ? 2 : letter === ' ' ? 4 : 6;
        }
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 ' + (x - 1) + ' 9');
        svg.setAttribute('aria-hidden', 'true');
        const pixels = document.createElementNS(svg.namespaceURI, 'path');
        pixels.setAttribute('fill', 'currentColor');
        pixels.setAttribute('d', path);
        svg.append(pixels);
        return svg;
    }

    const title = document.getElementById('welcome-title');
    const lines = Array.from(title.children);
    const lettering = lines.map(typeset);
    if (lettering.every(Boolean)) {
        title.setAttribute('aria-label', title.textContent);
        title.classList.add('pixel-type');
        lines.forEach((line, index) => line.replaceChildren(lettering[index]));
    }

    const hero = document.querySelector('.journey-hero');
    const sky = hero.querySelector('.horizon-media');
    hero.addEventListener('pointermove', event => {
        if (paused || event.pointerType !== 'mouse') return;
        sky.style.setProperty('--pan-x', (0.5 - event.clientX / innerWidth) * 1.65 + '%');
        sky.style.setProperty('--pan-y', (0.5 - event.clientY / innerHeight) * 1.65 + '%');
    });

    // Values in the markup are from the project's bundled sample CSVs.
    if (!paused && !preference.matches && !location.hash) {
        const counters = Array.from(document.querySelectorAll('.hero-stats strong'), el => {
            const end = Number(el.textContent.replaceAll(',', ''));
            return { el, end };
        });
        const format = new Intl.NumberFormat('en-IN');
        const start = performance.now();
        function count(time) {
            const part = paused ? 1 : Math.min(1, Math.max(0, (time - start) / 1100));
            for (const { el, end } of counters) {
                el.textContent = format.format(Math.round(end * (1 - (1 - part) ** 3)));
            }
            if (part < 1) requestAnimationFrame(count);
        }
        requestAnimationFrame(count);
    }

    const nav = document.querySelector('.journey-nav');
    const menu = nav.querySelector('.journey-menu');
    function setOpen(open) {
        nav.classList.toggle('is-open', open);
        menu.setAttribute('aria-expanded', String(open));
    }
    menu.addEventListener('click', () => {
        const next = !nav.classList.contains('is-open');
        setOpen(next);
        if (next) nav.querySelector('nav a').focus({ preventScroll: true });
    });
    document.addEventListener('click', event => {
        if (!menu.contains(event.target)) setOpen(false);
    });
    nav.addEventListener('focusout', event => {
        if (event.relatedTarget && !nav.contains(event.relatedTarget)) setOpen(false);
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && nav.classList.contains('is-open')) {
            setOpen(false);
            menu.focus();
        }
    });

    const finding = document.querySelector('.case-finding');
    const notes = [
        finding.textContent,
        'B invoices C one day later. Compare the goods and quantities on both invoices. What explains the ₹1,000 increase?',
        'C sells back to A, closing the loop. Match all three invoices to shipment records and payments before drawing a conclusion.'
    ];
    const trades = document.querySelectorAll('.ledger-items button');
    trades.forEach((button, index) => button.addEventListener('click', () => {
        trades.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
        finding.textContent = notes[index];
    }));

    const sections = [...nav.querySelectorAll('nav a')];
    const marks = [...document.querySelectorAll('.chapter-marks a')];
    const targets = links => links.map(link => document.querySelector(link.hash));
    const scenes = targets(sections), chapters = targets(marks);
    const narrow = matchMedia('(max-width: 760px) and (min-height: 581px)');
    const canvas = document.querySelector('.story-graph');
    graph = networkModel(canvas);
    if (graph) observer.observe(canvas);

    function mark(links, index, current) {
        if (links[index].hasAttribute('aria-current')) return;
        links.forEach(link => link.removeAttribute('aria-current'));
        links[index].setAttribute('aria-current', current);
    }
    function updateStory() {
        const scene = scenes.findLastIndex(section => section.getBoundingClientRect().top <= innerHeight * .48);
        const step = chapters.findLastIndex(article => article.getBoundingClientRect().top <= innerHeight * (narrow.matches ? .72 : .52));
        mark(sections, Math.max(0, scene), 'location');
        mark(marks, Math.max(0, step), 'step');
        graph?.setChapter(Math.max(0, step));
    }
    addEventListener('scroll', updateStory, { passive: true });
    addEventListener('resize', updateStory);
    updateStory();

    // Orthogonal rotations followed by a perspective projection. The sale markers
    // stay on the near hemisphere so all three remain readable as the graph turns.
    function networkModel(canvas) {
        const ctx = canvas.getContext('2d');
        if (!ctx) return null;
        const palette = getComputedStyle(document.body);
        const swatch = key => palette.getPropertyValue('--nt-' + key).trim();
        const lime = swatch('lime'), mint = swatch('mint'), paper = swatch('paper'), navy = swatch('navy');
        const tau = Math.PI * 2;
        const nodes = Array.from({ length: 165 }, (_, i) => {
            const y = 1 - (2 * i + 1) / 165;
            const radius = Math.sqrt(1 - y * y);
            const angle = i * Math.PI * (3 - Math.sqrt(5));
            return [Math.cos(angle) * radius, y, Math.sin(angle) * radius];
        });
        const distance = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
        const edges = [];
        nodes.forEach((node, i) => {
            for (let j = i + 1; j < nodes.length; j++) {
                if (distance(node, nodes[j]) < .107) edges.push([i, j]);
            }
        });

        let w, h, radius, chapter = 0, angle = 0, tilt = 0, spin = 0;
        let last = 0, frame = 0, dragging = false;
        const project = ([x, y, z]) => {
            const scale = 3.9 / (3.9 - z);
            return { x: w * .5 + x * radius * scale, y: h * .51 + y * radius * scale, scale };
        };
        function dot(point, size, fill) {
            ctx.beginPath();
            ctx.arc(point.x, point.y, size, 0, tau);
            ctx.fillStyle = fill;
            ctx.fill();
        }
        function segment(a, b) {
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
        }
        function draw() {
            if (!radius) return;
            ctx.clearRect(0, 0, w, h);
            const cos = Math.cos(angle + spin), sin = Math.sin(angle + spin);
            const ct = Math.cos(tilt), st = Math.sin(tilt);
            const points = nodes.map(([x, y, z]) => {
                const depth = z * cos - x * sin;
                return project([x * cos + z * sin, y * ct - depth * st, y * st + depth * ct]);
            });
            const glow = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, radius * 1.32);
            glow.addColorStop(0, '#1e488f');
            glow.addColorStop(.74, '#1e488f55');
            glow.addColorStop(1, 'transparent');
            ctx.fillStyle = glow;
            ctx.fillRect(0, 0, w, h);

            ctx.lineWidth = .9;
            ctx.strokeStyle = '#c7e3fa40';
            ctx.beginPath();
            for (const [a, b] of edges) segment(points[a], points[b]);
            ctx.stroke();
            ctx.beginPath();
            for (const rotation of [-.38, .56]) {
                ctx.moveTo(w / 2 + radius * 1.22 * Math.cos(rotation), h * .51 + radius * 1.22 * Math.sin(rotation));
                ctx.ellipse(w / 2, h * .51, radius * 1.22, radius * .52, rotation, 0, tau);
            }
            ctx.strokeStyle = '#74c3656b';
            ctx.stroke();
            points.forEach((p, i) => {
                const light = .5 + .5 * Math.sin(angle * 13 + i);
                dot(p, p.scale * (1.1 + light * 1.4), p.scale > 1 ? '#f6f7ed' : '#9dc4f286');
            });

            const places = [[-.52, .22, .78], [.04, -.5, .83], [.55, .29, .74]];
            const focus = places.slice(0, chapter === 0 ? 2 : 3).map(([x, y, z]) =>
                project([x + Math.sin(angle * 2 + y) * .06, y - tilt * .23, z]));
            const size = Math.max(14, Math.min(26, radius * .1));
            ctx.lineWidth = 2;
            for (let i = 0; i <= chapter; i++) {
                const a = focus[i], b = focus[(i + 1) % 3];
                const tint = i === 2 ? lime : mint;
                const direction = Math.atan2(b.y - a.y, b.x - a.x);
                ctx.strokeStyle = ctx.shadowColor = tint;
                ctx.shadowBlur = 12;
                ctx.beginPath();
                segment(a, b);
                ctx.stroke();
                const t = (angle * 1.65 + .5) % 1;
                dot({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t }, 3.5, paper);
                ctx.save();
                ctx.translate(b.x, b.y);
                ctx.rotate(direction);
                ctx.translate(-size - 5, 0);
                ctx.beginPath();
                ctx.moveTo(-8, -5);
                ctx.lineTo(0, 0);
                ctx.lineTo(-8, 5);
                ctx.stroke();
                ctx.restore();
            }
            focus.forEach((point, i) => {
                const tint = chapter === 2 ? lime : mint;
                ctx.shadowColor = tint;
                ctx.shadowBlur = 18;
                dot(point, size, tint);
                ctx.shadowBlur = 0;
                ctx.fillStyle = navy;
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.font = '600 ' + size * .86 + 'px Segoe UI, sans-serif';
                ctx.fillText('ABC'[i], point.x, point.y);
            });
        }

        new ResizeObserver(([entry]) => {
            ({ width: w, height: h } = entry.contentRect);
            const ratio = Math.min(1.75, devicePixelRatio || 1);
            canvas.width = Math.round(w * ratio);
            canvas.height = Math.round(h * ratio);
            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
            radius = Math.min(w * .34, h * .36);
            draw();
        }).observe(canvas);
        canvas.addEventListener('pointerdown', event => {
            if (!paused) {
                dragging = true;
                canvas.setPointerCapture(event.pointerId);
            }
        });
        canvas.addEventListener('lostpointercapture', () => { dragging = false; });
        canvas.addEventListener('pointermove', event => {
            if (paused) return;
            if (dragging) spin += event.movementX * .009;
            tilt = (event.offsetY / h - .5) * .42;
        });
        function tick(time) {
            if (time - last >= 32) {
                if (!dragging) angle += Math.min(60, time - last) * (preference.matches ? .000045 : .00017);
                last = time;
                draw();
            }
            frame = requestAnimationFrame(tick);
        }
        return {
            canvas,
            setChapter(index) {
                if (chapter !== index) {
                    chapter = index;
                    draw();
                }
            },
            setRunning(active) {
                if (active && !frame) frame = requestAnimationFrame(tick);
                if (!active && frame) {
                    cancelAnimationFrame(frame);
                    frame = 0;
                }
            }
        };
    }
})();
