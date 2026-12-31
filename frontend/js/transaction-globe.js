// A self-contained, illustrative transaction network. The routes are decorative.
// Latitude followed by pairs of west/east coastline longitudes. Sampled every
// 1.5 degrees from public-domain Natural Earth 1:110m land, rounded to degrees.
// https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson
const coast = [
    [-84,-172,-169,-151,172],
    [-82.5,-153,-59,-55,164],
    [-81,-149,-70,-52,-50,-35,160],
    [-79.5,-162,-159,-149,-77,-51,-43,-30,161],
    [-78,-158,-74,-48,-45,-35,165],
    [-76.5,-146,-70,-28,164],
    [-75,-139,-108,-105,-103,-100,-64,-17,165],
    [-73.5,-127,-125,-123,-121,-103,-98,-95,-85,-81,-79,-79,-78,-73,-61,-16,169],
    [-72,-102,-98,-75,-69,-67,-61,-11,68,71,171],
    [-70.5,-72,-69,-68,-62,6,10,12,22,24,68,73,161],
    [-69,-71,-70,-68,-64,33,35,41,70,78,156],
    [-67.5,-68,-65,48,60,82,146],
    [-66,-66,-62,53,56,102,104,113,114,135,136],
    [-64.5,-62,-61],
    [-55.5,-69,-68],
    [-54,-73,-71,-71,-67],
    [-52.5,-74,-70],
    [-51,-75,-69],
    [-49.5,-76,-68,69,70],
    [-48,-75,-66],
    [-46.5,-75,-67,168,170],
    [-45,-75,-66,167,171],
    [-43.5,-73,-65,146,147,170,173],
    [-42,-74,-65,145,148,171,174],
    [-40.5,-74,-62,175,177],
    [-39,-73,-62,174,178],
    [-37.5,-74,-57,140,150,175,176],
    [-36,-73,-57,139,150,174,175],
    [-34.5,-72,-58,-57,-54,19,21,116,119,135,136,137,138,138,151],
    [-33,-72,-53,18,28,116,124,134,138,138,152],
    [-31.5,-72,-51,18,30,116,131,131,153],
    [-30,-71,-50,17,31,115,153],
    [-28.5,-71,-49,16,32,115,154],
    [-27,-71,-49,15,33,114,153],
    [-25.5,-71,-48,15,33,45,46,114,153],
    [-24,-70,-46,14,36,44,47,113,152],
    [-22.5,-70,-42,14,36,43,48,114,150],
    [-21,-70,-41,13,35,44,48,116,149,165,166],
    [-19.5,-70,-40,13,35,44,49,121,147],
    [-18,-71,-39,12,37,44,49,122,146,177,179],
    [-16.5,-73,-39,12,40,44,50,124,138,141,146,167,168,179,180],
    [-15,-76,-39,12,41,47,50,125,136,142,145],
    [-13.5,-76,-39,13,41,49,50,130,136,142,144],
    [-12,-77,-38,14,40,133,134,136,137,142,143],
    [-10.5,-78,-36,13,40,150,151],
    [-9,-79,-35,13,39,125,126,141,143,147,149],
    [-7.5,-80,-35,13,39,107,113,138,147,158,159],
    [-6,-81,-35,12,39,106,107,134,135,138,147,149,151],
    [-4.5,-81,-38,11,39,103,106,122,123,136,145],
    [-3,-80,-40,10,40,102,106,111,112,112,116,119,120,121,122,128,130,132,135,136,142,151,152],
    [-1.5,-81,-45,9,42,101,104,110,117,119,122,131,134],
    [0,-80,-50,9,43,99,104,109,117],
    [1.5,-79,-50,9,45,99,102,103,104,109,118,128,129],
    [3,-78,-51,10,47,97,100,101,103,112,117],
    [4.5,-77,-52,-8,-7,6,8,8,48,96,98,101,103,114,119],
    [6,-77,-57,-11,1,5,49,100,102,116,118,125,126],
    [7.5,-81,-80,-78,-59,-13,50,80,82,99,100,122,123,124,127],
    [9,-84,-82,-81,-78,-76,-61,-13,50,77,78,80,81,98,100,105,106,125,126],
    [10.5,-86,-83,-76,-72,-71,-66,-64,-63,-62,-61,-15,44,45,51,76,80,98,99,104,107,119,120],
    [12,-87,-84,-72,-71,-16,43,75,80,98,100,103,109,125,126],
    [13.5,-90,-84,-17,42,43,47,75,80,98,109,122,123,123,124],
    [15,-93,-83,-17,40,43,51,74,80,98,109,120,122],
    [16.5,-99,-88,-17,39,43,53,73,82,94,97,97,108,120,122],
    [18,-103,-88,-78,-76,-72,-71,-67,-66,-16,38,42,56,73,84,94,106,121,122],
    [19.5,-156,-155,-105,-96,-91,-87,-73,-70,-16,37,41,58,73,85,94,106,109,111],
    [21,-105,-97,-90,-87,-78,-76,-17,37,39,59,70,72,73,87,92,107,110,111],
    [22.5,-106,-98,-84,-83,-82,-79,-16,36,39,60,70,91,92,114,114,115,120,121],
    [24,-111,-110,-107,-98,-16,36,38,57,67,118,120,122],
    [25.5,-112,-111,-109,-97,-81,-80,-15,35,37,50,51,52,59,119],
    [27,-114,-112,-110,-97,-82,-80,-14,34,36,50,53,56,57,120],
    [28.5,-114,-113,-112,-96,-83,-81,-11,33,33,34,35,48,51,122],
    [30,-116,-115,-113,-89,-86,-84,-84,-81,-10,49,50,122],
    [31.5,-117,-115,-114,-81,-10,16,20,27,30,31,35,122,130,131],
    [33,-117,-79,-9,12,35,121,130,132,132,133],
    [34.5,-120,-77,-7,10,36,120,126,127,131,134,135,137],
    [36,-122,-76,-6,-5,0,11,36,120,126,129,136,141],
    [37.5,-123,-76,-9,-1,13,15,21,23,27,50,54,119,120,122,126,129,138,141],
    [39,-124,-76,-76,-75,-9,0,16,17,21,23,27,49,54,118,125,128,140,142],
    [40.5,-124,-74,-9,1,8,10,15,18,19,24,26,27,29,50,53,121,122,129,140,142],
    [42,-124,-71,-9,3,12,15,19,28,33,35,42,48,52,53,54,130,140,141],
    [43.5,-124,-70,-8,-5,-2,7,10,14,16,28,40,48,51,135,141,145],
    [45,-124,-67,-65,-62,-1,12,15,30,34,36,37,47,51,137,142,143],
    [46.5,-124,-65,-64,-63,-61,-60,-2,31,32,35,38,50,53,138,142,143,143,144],
    [48,-125,-123,-122,-70,-69,-65,-59,-53,-4,140,142,143],
    [49.5,-127,-125,-124,-67,-64,-62,-58,-56,-55,-54,-2,-1,-1,140,142,144],
    [51,-128,-59,-57,-56,-5,1,2,141,142,144],
    [52.5,-128,-82,-79,-56,-9,-7,-4,2,4,141,142,143,156,158],
    [54,-133,-132,-130,-82,-79,-57,-9,-6,-3,0,9,14,15,137,138,140,142,143,156,160],
    [55.5,-163,-161,-132,-86,-78,-60,-6,-5,-5,-2,8,10,11,13,13,14,21,136,155,162],
    [57,-159,-157,-155,-153,-133,-90,-77,-61,-6,-2,8,10,12,16,21,139,156,163],
    [58.5,-157,-154,-138,-93,-78,-68,-67,-63,-5,-3,6,9,11,17,24,141,159,162],
    [60,-167,-166,-164,-153,-152,-148,-142,-95,-77,-70,-65,-64,5,19,23,24,29,155,161,165,166,167],
    [61.5,-166,-94,-78,-72,-49,-43,5,17,21,157,159,162,164,173],
    [63,-170,-169,-165,-91,-71,-68,-66,-65,-51,-42,7,18,21,179],
    [64.5,-174,-173,-165,-164,-161,-88,-86,-82,-78,-75,-74,-66,-52,-41,-22,-15,11,21,24,35,37,178],
    [66,-180,-179,-179,-170,-167,-86,-74,-68,-66,-62,-54,-36,-24,-21,-20,-18,-18,-15,13,24,24,35,41,180],
    [67.5,-180,-176,-164,-109,-109,-96,-96,-88,-87,-81,-77,-75,-73,-64,-54,-33,14,41,44,46,48,73,75,180],
    [69,-164,-138,-136,-118,-114,-108,-105,-102,-99,-98,-97,-96,-94,-91,-90,-89,-86,-81,-77,-68,-51,-26,17,37,61,66,68,73,75,169,171,180],
    [70.5,-161,-151,-114,-103,-96,-92,-89,-69,-55,-26,-24,-23,24,31,67,73,74,160],
    [72,-126,-120,-119,-108,-108,-105,-101,-97,-90,-75,-55,-23,51,56,69,73,75,76,76,81,81,128,139,150],
    [73.5,-124,-116,-107,-105,-101,-97,-96,-91,-89,-86,-84,-82,-81,-78,-56,-21,54,57,81,113,114,119,123,127,140,143],
    [75,-113,-106,-100,-98,-97,-94,-93,-80,-58,-20,56,61,87,113,138,144,147,150],
    [76.5,-122,-118,-110,-108,-101,-98,-96,-91,-89,-79,-70,-21,65,69,101,107,107,112],
    [78,-113,-110,-101,-100,-98,-96,-86,-77,-73,-20,13,19,21,24,100,101],
    [79.5,-95,-86,-86,-74,-66,-19,11,19,21,25,93,100],
    [81,-94,-92,-90,-67,-65,-14,94,97],
    [82.5,-86,-84,-83,-62,-47,-22]
];

const rad = Math.PI / 180;
const tau = 2 * Math.PI;
function sphere(lat, lon) {
    const r = Math.cos(lat * rad);
    return [r * Math.sin(lon * rad), -Math.sin(lat * rad), r * Math.cos(lon * rad)];
}

// Subdivide an elevated route into a chain of positions on a great circle.
function route(from, to) {
    return Array.from({ length: 41 }, (_, i) => {
        const t = i / 40;
        const p = from.map((a, k) => a + t * (to[k] - a));
        const scale = (1.01 + .24 * Math.sin(t * Math.PI)) / Math.hypot(...p);
        return p.map(n => n * scale);
    });
}

export function mountGlobe() {
    const title = document.querySelector('.header-content, .chat-header-info');
    if (!title) return;
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.className = 'nt-globe';
    canvas.setAttribute('aria-hidden', 'true');
    title.after(canvas);

    const land = [];
    for (const [y, ...row] of coast) {
        const step = 1.55 / Math.cos(y * rad);
        for (let j = 0; j < row.length; j += 2) {
            for (let x = Math.round(row[j] / step) * step; x < row[j+1]; x += step)
                land.push(sphere(y, x));
        }
    }
    const cities = [[19,73],[25,55],[1,104],[35,140],[51,0],[-1,37],
        [40,-74],[-23,-47],[37,-122],[-34,151],[31,121],[30,31]];
    const hubs = cities.map(p => sphere(...p));
    const arcs = [[0,1],[0,2],[0,10],[1,4],[2,9],[10,3],[3,8],[1,5],[5,7],
        [6,4],[6,7],[8,6],[7,8],[11,4],[11,0]].map(([a,b]) => route(hubs[a], hubs[b]));

    let width, height, radius, ratio, visible = true, lastFrame = null;
    let drag = null, turn = 0, speed = 0;
    // Horizontal dragging spins the decorative globe. Let a vertical swipe
    // scroll the page and release capture if the browser takes over.
    canvas.addEventListener('pointerdown', event => {
        if (!event.isPrimary || event.button !== 0 || !radius) return;
        canvas.setPointerCapture(event.pointerId);
        speed = 0;
        drag = { id: event.pointerId, x: event.clientX, at: event.timeStamp };
    });
    canvas.addEventListener('pointermove', event => {
        if (drag?.id !== event.pointerId) return;
        const angle = (event.clientX - drag.x) / radius;
        turn += angle;
        speed = Math.max(-9, Math.min(9, angle * 1000 / Math.max(8, event.timeStamp - drag.at)));
        drag.x = event.clientX;
        drag.at = event.timeStamp;
    });
    canvas.addEventListener('lostpointercapture', event => {
        if (drag?.id !== event.pointerId) return;
        if (event.timeStamp - drag.at > 90) speed = 0;
        drag = null;
    });
    const dot = (x, y, r, fill) => {
        ctx.fillStyle = fill;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, tau);
        ctx.fill();
    };
    function paint(time, pointer) {
        const dt = lastFrame ? Math.min(.09, (time - lastFrame[0]) * 2) : 0;
        lastFrame = [time, pointer];
        if (!visible || !radius) return;
        if (!drag) {
            turn += speed * dt;
            speed *= Math.exp(-dt * 3.8);
        }
        const yaw = -1.26 + time * .21 + turn + (pointer.x - .5) * .54;
        const pitch = .29 + .09 * Math.sin(time * .44) + (pointer.y - .5) * .34;
        const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
        // Rotate longitude, then tilt in camera space. Z faces the viewer.
        function project([x, y, z]) {
            const d = z * cy - x * sy;
            return [(x * cy + z * sy) * radius, (y * cp + d * sp) * radius, d * cp - y * sp];
        }
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        ctx.clearRect(0, 0, width, height);
        ctx.translate(width * .5, height * .5 + Math.sin(time) * 2);
        ctx.rotate(-.18 + .08 * (pointer.x - .5));
        const r = radius;
        const glow = ctx.createRadialGradient(0, 0, r * .77, 0, 0, r * 1.4);
        glow.addColorStop(0, '#59ffcb91');
        glow.addColorStop(.45, '#38afe72a');
        glow.addColorStop(1, '#4497f000');
        dot(0, 0, r * 1.4, glow);

        // The rear half of each orbital plane passes behind the planet.
        function ring(front, i) {
            ctx.save();
            ctx.rotate(i ? .47 : -.09);
            const rx = r * (i ? 1.26 : 1.57);
            const ry = r * (.29 + .063 * Math.cos(time * .47 + i));
            ctx.beginPath();
            ctx.ellipse(0, 0, rx, ry, 0, front ? 0 : Math.PI, front ? Math.PI : tau);
            ctx.strokeStyle = front ? (i ? '#b9ebff99' : '#dbf975c9') : '#d6f3ff55';
            ctx.lineWidth = .85;
            ctx.stroke();
            const t = (time * (i ? .76 : .59) + (i ? 4 : .38)) % tau;
            if ((t < Math.PI) === front) {
                const x = Math.cos(t) * rx, y = Math.sin(t) * ry;
                ctx.shadowBlur = 11;
                ctx.shadowColor = i ? '#b9ebff' : '#dbe64c';
                dot(x, y, r * .046, ctx.shadowColor);
                dot(x - 1, y - 1, r * .023, '#fff');
            }
            ctx.restore();
        }
        ring(false, 0);
        ring(false, 1);
        const ocean = ctx.createRadialGradient(-r * .32, -r * .62, 0, 0, 0, r);
        ocean.addColorStop(0, '#197c92');
        ocean.addColorStop(.49, '#073c72');
        ocean.addColorStop(.8, '#001933');
        ocean.addColorStop(.94, '#0a4970');
        ocean.addColorStop(1, '#60e1ca');
        dot(0, 0, r, ocean);
        ctx.save();
        ctx.clip();
        ctx.beginPath();
        for (let lat = -75; lat < 90; lat += 15) {
            ctx.moveTo(Math.cos(lat*rad) * r, -Math.sin(lat*rad) * cp * r);
            ctx.ellipse(0, -Math.sin(lat*rad) * cp * r, Math.cos(lat*rad)*r,
                Math.cos(lat*rad)*r*sp, 0, 0, tau);
        }
        for (let k = 0; k < 24; k++) {
            let started = false;
            for (let lat = -90; lat <= 90; lat += 5) {
                const [x,y,z] = project(sphere(lat, k * 15));
                if (z <= 0) { started = false; continue; }
                if (started) ctx.lineTo(x, y);
                else ctx.moveTo(x,y);
                started = true;
            }
        }
        ctx.lineWidth = .5;
        ctx.strokeStyle = '#95dbff39';
        ctx.stroke();

        const earth = ctx.createLinearGradient(0, -r, r * .4, r);
        earth.addColorStop(0, '#f6f7ed');
        earth.addColorStop(.4, '#a2f4ab');
        earth.addColorStop(1, '#51a5e7');
        ctx.beginPath();
        const stride = r < 52 ? 3 : r < 73 ? 2 : 1;
        for (let i = 0; i < land.length; i += stride) {
            const [x,y,z] = project(land[i]);
            if (z <= 0) continue;
            const size = Math.max(.47, r * .0105 * Math.sqrt(stride)) * (.45 + z * .66);
            ctx.moveTo(x + size, y);
            ctx.arc(x, y, size, 0, tau);
        }
        ctx.fillStyle = earth;
        ctx.fill();
        ctx.restore();

        arcs.forEach((arc, index) => {
            const path = arc.map(project);
            let started = false;
            ctx.beginPath();
            for (const [x,y,z] of path) {
                if (z < 0 && x*x + y*y < r*r) { started = false; continue; }
                if (started) ctx.lineTo(x, y);
                else ctx.moveTo(x, y);
                started = true;
            }
            ctx.strokeStyle = index % 3 === 1 ? '#c7e4ff9c' : '#dbe64cd6';
            ctx.lineWidth = .93;
            ctx.stroke();
            const [x,y,z] = path[Math.floor(((time * .59 + index * .38) % 1) * 40)];
            if (z > 0) dot(x,y,1.45,'#f6f7ed');
        });
        for (const hub of hubs) {
            const [x,y,z] = project(hub);
            if (z < .06) continue;
            dot(x,y,5,'#dbe64c49');
            dot(x,y,2.6,'#dbe64c');
            dot(x,y,1.3,'white');
        }
        ring(true, 1);
        ring(true, 0);
    }
    new ResizeObserver(([entry]) => {
        ({width, height} = entry.contentRect);
        ratio = Math.min(Math.max(devicePixelRatio, 1.5), 2);
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        radius = Math.min(width * .308, height * .388);
        if (lastFrame) paint(...lastFrame);
    }).observe(canvas);
    new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        if (visible && lastFrame) paint(...lastFrame);
    }).observe(canvas);
    return paint;
}
