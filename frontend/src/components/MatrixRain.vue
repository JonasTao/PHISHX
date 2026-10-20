<template>
  <canvas ref="canvasRef" class="tech-bg" :style="{ opacity }" />
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  opacity: { type: Number, default: 0.4 },
  density: { type: Number, default: 50 }
})

const canvasRef = ref()
let ctx = null
let raf = null
let particles = []
let w = 0
let h = 0

function rand(min, max) { return Math.random() * (max - min) + min }

function createParticle() {
  return {
    x: Math.random() * w,
    y: Math.random() * h,
    size: rand(1, 2.5),
    speedX: rand(-0.3, 0.3),
    speedY: rand(-0.3, 0.3),
    color: Math.random() > 0.7 ? '#a855f7' : '#00d4ff',
    alpha: rand(0.3, 0.9),
    pulse: rand(0, Math.PI * 2),
    pulseSpeed: rand(0.01, 0.03)
  }
}

function resize() {
  const c = canvasRef.value
  if (!c) return
  w = window.innerWidth
  h = window.innerHeight
  c.width = w
  c.height = h
  particles = Array.from({ length: props.density }, createParticle)
}

function draw() {
  raf = requestAnimationFrame(draw)
  if (document.hidden) return

  ctx.fillStyle = 'rgba(10, 14, 26, 0.15)'
  ctx.fillRect(0, 0, w, h)

  for (const p of particles) {
    p.pulse += p.pulseSpeed
    p.x += p.speedX
    p.y += p.speedY

    if (p.x < 0) p.x = w
    if (p.x > w) p.x = 0
    if (p.y < 0) p.y = h
    if (p.y > h) p.y = 0

    const glow = (Math.sin(p.pulse) + 1) / 2

    ctx.save()
    ctx.globalAlpha = p.alpha * (0.4 + glow * 0.6)
    ctx.fillStyle = p.color
    ctx.shadowBlur = 8 + glow * 6
    ctx.shadowColor = p.color
    ctx.beginPath()
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2)
    ctx.fill()
    ctx.restore()
  }

  // 连接相近粒子
  ctx.strokeStyle = 'rgba(0, 212, 255, 0.08)'
  ctx.lineWidth = 0.5
  for (let i = 0; i < particles.length; i++) {
    for (let j = i + 1; j < particles.length; j++) {
      const dx = particles[i].x - particles[j].x
      const dy = particles[i].y - particles[j].y
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist < 120) {
        ctx.globalAlpha = (1 - dist / 120) * 0.3
        ctx.beginPath()
        ctx.moveTo(particles[i].x, particles[i].y)
        ctx.lineTo(particles[j].x, particles[j].y)
        ctx.stroke()
      }
    }
  }
  ctx.globalAlpha = 1
}

onMounted(() => {
  ctx = canvasRef.value.getContext('2d')
  resize()
  window.addEventListener('resize', resize)
  raf = requestAnimationFrame(draw)
})

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('resize', resize)
})
</script>

<style scoped>
.tech-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
}
</style>
