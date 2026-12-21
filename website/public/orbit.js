// Draw the dense filament field only on resize. Animate the orbiting lights separately.
const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d');
const field = document.createElement('canvas');
const ink = field.getContext('2d');
const toggle = document.querySelector('#motion');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let paused = reduced.matches;
let visible = false;
let frame;
let phase = 0;
let lastTime = 0;

function glow(c, x, y, size, color) {
  const halo = c.createRadialGradient(x, y, 0, x, y, size);
  halo.addColorStop(0, 'white');
  halo.addColorStop(.09, color);
  halo.addColorStop(.28, color + '55');
  halo.addColorStop(1, color + '00');
  c.fillStyle = halo;
  c.fillRect(x-size, y-size, size*2, size*2);
}

function orbit(c, i) {
  c.rotate(-.48 + i * .32);
  c.scale(335 - i*18, 138 + i*43);
}

function drawField() {
  const scale = Math.min(devicePixelRatio, 2);
  field.width = canvas.width = canvas.clientWidth * scale;
  field.height = canvas.height = canvas.clientHeight * scale;
  const unit = Math.min(canvas.width/745, canvas.height/610);
  for (const c of [ink, ctx]) {
    c.translate(canvas.width/2, canvas.height/2);
    c.scale(unit, unit);
  }
  let seed = 35;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  ink.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 980; i++) {
    const x = random()*720-360, y = random()*600-300;
    ink.globalAlpha = random() * Math.max(0, 1-Math.hypot(x/360,y/300));
    ink.fillStyle = '#b6baff';
    ink.fillRect(x,y,1.6,1.6);
    if (i%21 === 0) glow(ink,x,y,10,'#938aff');
  }
  ink.globalAlpha = 1;
  for (let i = 0; i < 4; i++) {
    ink.save();
    orbit(ink,i);
    ink.beginPath();
    ink.arc(0,0,1,0,2*Math.PI);
    ink.restore();
    ink.strokeStyle = '#939cff3d';
    ink.stroke();
  }

  // Follow a rippled torus, twisting strands around its cross section.
  ink.rotate(-.54);
  for (let j = 0; j < 155; j++) {
    const offset = random()*6.28;
    const radius = 54 + random()*40;
    const dust = j%3 === 0;
    let prev;
    for (let k = 0; k <= 530; k++) {
      const t = k * 2*Math.PI/530;
      const twist = offset + t*3;
      const r = 176 + radius*Math.cos(twist) + 20*Math.sin(3*t);
      const x = r*Math.cos(t);
      const y = .69*r*Math.sin(t) + .72*radius*Math.sin(twist) + 36*Math.cos(2*t);
      const hue = 234 - x*.16 + Math.sin(twist)*13;
      const light = .32 + .24*Math.sin(twist-t);
      const color = 'hsl('+hue+' 94% 65%)';
      if (!dust && prev) {
        ink.strokeStyle = color;
        ink.globalAlpha = light*.24;
        ink.lineWidth = .72;
        ink.beginPath();
        ink.moveTo(...prev);
        ink.lineTo(x,y);
        ink.stroke();
      }
      prev = [x,y];
      const scatter = dust ? 62 : 3;
      ink.fillStyle = color;
      ink.globalAlpha = light * random();
      const size = random()*1.85;
      ink.fillRect(x+scatter*(random()-.5),y+scatter*(random()-.5),size,size);
      if (random()<.0008) glow(ink,x,y,18,'#acafff');
    }
  }
  paint();
}

function paint() {
  ctx.save();
  ctx.resetTransform();
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(field,0,0);
  ctx.restore();
  for (let i = 0; i < 8; i++) {
    ctx.save();
    orbit(ctx,i%4);
    const t = phase*(1+i%3*.35) + i*2.36;
    const point = ctx.getTransform().transformPoint({x: Math.cos(t), y: Math.sin(t)});
    ctx.restore();
    const local = ctx.getTransform().inverse().transformPoint(point);
    glow(ctx,local.x,local.y,22,i%2 ? '#958aff' : '#63deff');
  }
}

function animate(time) {
  phase += Math.min(60,time-lastTime)*.00021;
  lastTime = time;
  paint();
  frame = requestAnimationFrame(animate);
}

function update() {
  cancelAnimationFrame(frame);
  toggle.classList.toggle('paused', paused);
  toggle.setAttribute('aria-label', paused ? 'Play animation' : 'Pause animation');
  if (!paused && visible) frame = requestAnimationFrame(animate);
}

toggle.hidden = false;
toggle.onclick = () => { paused = !paused; update(); };
reduced.onchange = () => { paused = reduced.matches; update(); };
new ResizeObserver(drawField).observe(canvas);
new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update(); }).observe(canvas);
