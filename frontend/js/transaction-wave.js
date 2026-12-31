/* A decorative mesh of transaction paths. This scene never reads customer data. */
(() => {
    'use strict';
    const body = document.body;
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    canvas.className = 'nt-backdrop';
    canvas.setAttribute('aria-hidden', 'true');
    const pause = document.createElement('button');
    pause.className = 'nt-motion-key';
    pause.type = 'button';
    body.prepend(pause, canvas);

    const theme = getComputedStyle(body);
    const swatch = name => theme.getPropertyValue('--nt-' + name).trim();
    const lime = swatch('lime'), mint = swatch('mint'), paper = swatch('paper');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const pointer = { x: .72, y: .3, tx: .72, ty: .3, strength: 0 };
    const phase = body.dataset.page.length * .37;
    let width, height, top, amplitude, cols, rows, size, lineColor, halo;
    let time = 0, last = 0, frame = 0, paused = reduced.matches, active = false;
    let paintGlobe;
    async function addGlobe() {
        const { mountGlobe } = await import('/js/transaction-globe.js');
        paintGlobe = mountGlobe();
        paintGlobe?.(time, pointer);
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', addGlobe, { once: true });
    } else {
        addGlobe();
    }

    function resize() {
        width = canvas.clientWidth;
        height = canvas.clientHeight;
        if (!width || !height) return;
        const compact = width < 760;
        const ratio = Math.min(devicePixelRatio || 1, 1.5, Math.sqrt(2900000 / (width * height)));
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        const bar = document.querySelector('.nt-nav');
        top = bar.offsetHeight + (compact ? 67 : Math.min(115, height * .09 + 27));
        amplitude = compact ? 38 : Math.max(48, Math.min(78, width * .041));
        cols = compact ? 42 : Math.min(106, Math.ceil(width / 17));
        rows = compact ? 14 : 22;
        size = compact ? .8 : 1;
        lineColor = ctx.createLinearGradient(0, 0, width, 0);
        lineColor.addColorStop(0, '#70a8f0');
        lineColor.addColorStop(.32, '#629ff0');
        lineColor.addColorStop(.55, mint);
        lineColor.addColorStop(.74, lime);
        lineColor.addColorStop(1, mint);
        halo = ctx.createRadialGradient(0, 0, 1, 0, 0, 13);
        halo.addColorStop(0, '#effba1ee');
        halo.addColorStop(.2, '#dbe64c66');
        halo.addColorStop(1, '#74c36500');
        draw();
    }

    // Project parallel paths at increasing depths. The sine waves change phase
    // across rows, while a local displacement follows the user's pointer.
    function project(u, v, base, scale) {
        const depth = 1 / (1.35 - .56 * v);
        const x = .5 + (u - .5) * depth + (pointer.x - .5) * .08 * v;
        const dx = x - pointer.x;
        const dy = (base - pointer.y * height) / height;
        const distance = Math.sqrt(dx * dx + .32 * dy * dy);
        const ripple = Math.exp(-distance * 4.7) * pointer.strength;
        const wave = .66 * Math.sin(8.6 * x + 3.7 * v - time + phase)
            + .29 * Math.sin(14 * x - 3.2 * v + time * .72)
            + .16 * Math.cos(5 * x + time + v)
            + ripple * .64 * Math.sin(distance * 17 - time * 2 + v * 2);
        const y = base + scale * ((v - .5) * 1.52 + wave * depth + (pointer.y - .5) * .46);
        return { x: x * width, y, depth, ripple };
    }

    function point(p, radius, fill) {
        ctx.fillStyle = fill;
        ctx.beginPath();
        ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
        ctx.fill();
    }

    function ribbon(base, scale, opacity, count) {
        let previous;
        for (let row = 0; row < count; row++) {
            const v = row / (count - 1);
            const path = [];
            ctx.beginPath();
            for (let col = 0; col <= cols; col++) {
                const p = project(col / cols * 1.52 - .26, v, base, scale);
                path.push(p);
                ctx.lineTo(p.x, p.y);
            }
            ctx.strokeStyle = lineColor;
            ctx.lineWidth = .65 + .42 * v;
            ctx.globalAlpha = opacity * (.1 + v * .19);
            ctx.stroke();

            ctx.beginPath();
            if (previous) {
                for (let col = 0; col < cols; col += 2) {
                    ctx.moveTo(path[col].x, path[col].y);
                    ctx.lineTo(previous[col].x, previous[col].y);
                }
            }
            ctx.globalAlpha = opacity * .13;
            ctx.stroke();

            ctx.beginPath();
            for (const p of path) {
                const r = (.64 + v * .47 + p.ripple * 1.16) * size;
                ctx.moveTo(p.x + r, p.y);
                ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
            }
            ctx.globalAlpha = opacity * (.3 + .52 * v);
            ctx.fillStyle = lineColor;
            ctx.fill();

            // Luminous packets move in both directions between invoice locations.
            if (row % 3 === 1) {
                const route = ((row * .382 + time * .056) % 1);
                const p = project(row % 2 ? route : 1 - route, v, base, scale);
                ctx.globalAlpha = opacity;
                ctx.save();
                ctx.translate(p.x, p.y);
                ctx.fillStyle = halo;
                ctx.fillRect(-13, -13, 26, 26);
                ctx.restore();
                point(p, (2 + p.ripple) * size, paper);
            }
            previous = path;
        }
    }

    function draw() {
        if (!width || !height) return;
        ctx.clearRect(0, 0, width, height);
        ribbon(top, amplitude, .94, rows);
        ribbon(height * .84, amplitude * 2.65, .52, 10);
        ctx.globalAlpha = 1;
        paintGlobe?.(time, pointer);
    }

    function tick(now) {
        const dt = Math.min(now - last, 90);
        const gentle = reduced.matches;
        if (dt >= (gentle ? 62 : 32)) {
            last = now;
            time += dt * (gentle ? .00013 : .0005);
            pointer.x += (pointer.tx - pointer.x) * .115;
            pointer.y += (pointer.ty - pointer.y) * .115;
            pointer.strength += ((active ? 1 : 0) - pointer.strength) * .12;
            draw();
        }
        frame = requestAnimationFrame(tick);
    }

    function sync() {
        cancelAnimationFrame(frame);
        pause.textContent = paused ? 'Resume background motion' : 'Pause background motion';
        body.classList.toggle('nt-motion-paused', paused);
        if (paused) endHover();
        else if (!document.hidden) frame = requestAnimationFrame(tick);
    }

    let hovered;
    const panels = '.metric-card, .stat-card, .metric-stat, .report-template, .upload-card, .quick-action-btn';
    function endHover() {
        for (const prop of ['--light-x', '--light-y', '--tilt-x', '--tilt-y']) {
            hovered?.style.removeProperty(prop);
        }
        hovered = null;
    }
    window.addEventListener('pointermove', event => {
        if (paused || !width || !height) return;
        active = true;
        pointer.tx = event.clientX / width;
        pointer.ty = event.clientY / height;
        const card = event.target.closest?.(panels);
        if (hovered !== card) endHover();
        if (!card || event.pointerType !== 'mouse') return;
        hovered = card;
        const rect = card.getBoundingClientRect();
        const x = event.clientX - rect.left, y = event.clientY - rect.top;
        card.style.setProperty('--light-x', x + 'px');
        card.style.setProperty('--light-y', y + 'px');
        card.style.setProperty('--tilt-x', (.5 - y / rect.height) * 6 + 'deg');
        card.style.setProperty('--tilt-y', (x / rect.width - .5) * 7 + 'deg');
    }, { passive: true });
    document.documentElement.addEventListener('pointerleave', () => {
        active = false;
        endHover();
    });
    pause.addEventListener('click', () => {
        paused = !paused;
        sync();
    });
    document.addEventListener('visibilitychange', sync);
    reduced.addEventListener('change', () => {
        paused = reduced.matches;
        sync();
    });
    window.addEventListener('pageshow', sync);
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    observer.observe(document.querySelector('.nt-nav'));
    resize();
    sync();
})();
