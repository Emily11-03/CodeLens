<!-- 全屏环境光背景（视觉方案）：三层 radial 渐变 + #fx 画布粒子
  - 纯装饰，pointer-events:none，z-index 负层，不参与信息编码与交互。
  - 3 团蓝/紫/粉大光晕缓慢漂移（透明度约 0.12）；46 颗细粒子以正弦轨迹上浮。
  - 帧率上限 30fps；页面隐藏(document.hidden)时暂停；尊重 prefers-reduced-motion。
-->
<template>
  <div class="aurora-root" aria-hidden="true">
    <div class="aurora-glow"></div>
    <canvas ref="canvas" class="fx-canvas"></canvas>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const canvas = ref(null)
const FPS = 30
const INTERVAL = 1000 / FPS
const PARTICLE_COUNT = 46

// 3 团大光晕（蓝/紫/粉），缓慢漂移
const GLOWS = [
  { color: [111, 128, 226], x: 0.18, y: 0.16, ax: 0.06, ay: 0.05, sx: 0.00006, sy: 0.00005, ph: 0, rl: 0.55 },
  { color: [154, 126, 214], x: 0.82, y: 0.24, ax: 0.07, ay: 0.06, sx: 0.00005, sy: 0.00007, ph: 1.6, rl: 0.6 },
  { color: [224, 143, 176], x: 0.5, y: 0.86, ax: 0.06, ay: 0.05, sx: 0.00007, sy: 0.00005, ph: 3.1, rl: 0.55 },
]

let raf = 0
let last = 0
let prevT = 0
let particles = []
let w = 0
let h = 0
let reduced = false

function initParticles() {
  particles = []
  for (let i = 0; i < PARTICLE_COUNT; i++) {
    particles.push({
      baseX: Math.random() * w,
      y: Math.random() * h,
      r: 0.6 + Math.random() * 1.5,
      speed: 6 + Math.random() * 16, // px/s 上浮
      amp: 8 + Math.random() * 22,
      freq: 0.4 + Math.random() * 0.9,
      phase: Math.random() * Math.PI * 2,
    })
  }
}

function resize() {
  const el = canvas.value
  if (!el) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  w = el.clientWidth
  h = el.clientHeight
  el.width = Math.round(w * dpr)
  el.height = Math.round(h * dpr)
  const ctx = el.getContext('2d')
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  initParticles()
}

function draw(t) {
  const el = canvas.value
  if (!el) return
  const ctx = el.getContext('2d')
  const dt = prevT ? Math.min((t - prevT) / 1000, 0.1) : 0.033
  prevT = t
  ctx.clearRect(0, 0, w, h)

  // 3 团缓慢漂移的大光晕
  for (const g of GLOWS) {
    const cx = (g.x + Math.sin(t * g.sx + g.ph) * g.ax) * w
    const cy = (g.y + Math.cos(t * g.sy + g.ph) * g.ay) * h
    const rad = g.rl * Math.max(w, h)
    const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, rad)
    grad.addColorStop(0, `rgba(${g.color[0]},${g.color[1]},${g.color[2]},0.12)`)
    grad.addColorStop(1, `rgba(${g.color[0]},${g.color[1]},${g.color[2]},0)`)
    ctx.fillStyle = grad
    ctx.beginPath()
    ctx.arc(cx, cy, rad, 0, Math.PI * 2)
    ctx.fill()
  }

  // 46 颗细粒子：正弦横向摆动 + 缓慢上浮
  for (const p of particles) {
    p.y -= p.speed * dt
    if (p.y < -12) {
      p.y = h + 12
      p.baseX = Math.random() * w
    }
    const x = p.baseX + Math.sin(t * 0.001 * p.freq + p.phase) * p.amp
    ctx.beginPath()
    ctx.arc(x, p.y, p.r, 0, Math.PI * 2)
    ctx.fillStyle = 'rgba(122, 132, 210, 0.35)'
    ctx.fill()
  }
}

function loop(t) {
  raf = requestAnimationFrame(loop)
  if (document.hidden) return
  if (t - last < INTERVAL) return // 限帧 ≤30fps
  last = t
  draw(t)
}

function start() {
  if (raf) cancelAnimationFrame(raf)
  last = 0
  prevT = 0
  raf = requestAnimationFrame(loop)
}

function onVisibility() {
  if (document.hidden) {
    if (raf) { cancelAnimationFrame(raf); raf = 0 }
  } else {
    start()
  }
}

function onResize() {
  resize()
}

onMounted(() => {
  reduced = typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  resize()
  if (reduced) {
    draw(0) // 静态一帧
  } else {
    start()
  }
  window.addEventListener('resize', onResize)
  document.addEventListener('visibilitychange', onVisibility)
})

onBeforeUnmount(() => {
  if (raf) cancelAnimationFrame(raf)
  window.removeEventListener('resize', onResize)
  document.removeEventListener('visibilitychange', onVisibility)
})
</script>

<style scoped>
.aurora-root {
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  overflow: hidden;
}
/* 三层 radial 渐变（首屏环境光） */
.aurora-glow {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(60vmax 60vmax at 12% -8%, rgba(111, 128, 226, 0.22), transparent 60%),
    radial-gradient(55vmax 55vmax at 92% 6%, rgba(224, 143, 176, 0.20), transparent 62%),
    radial-gradient(70vmax 70vmax at 50% 108%, rgba(154, 126, 214, 0.18), transparent 60%);
}
.fx-canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}
</style>