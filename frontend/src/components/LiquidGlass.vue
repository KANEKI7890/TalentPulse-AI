<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    radius?: number
    bevelDepth?: number
    scale?: number
    aberration?: number
    frost?: number
    tint?: number
    interactive?: boolean
    tag?: string
  }>(),
  {
    radius: 24,
    bevelDepth: 14,
    scale: 30,
    aberration: 2,
    frost: 14,
    tint: 0.52,
    interactive: true,
    tag: 'div',
  },
)

const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '')
const filterId = `lg-refract-${uid}`

const hostRef = ref<HTMLElement | null>(null)
const boxSize = ref({ width: 0, height: 0 })
const displacementUrl = ref('')
const pointer = ref({ x: 50, y: 50, active: false })

const isChromium =
  typeof navigator !== 'undefined' &&
  /Chrome|Chromium|Edg|OPR|Brave/i.test(navigator.userAgent) &&
  !/Firefox/i.test(navigator.userAgent)

let resizeObserver: ResizeObserver | null = null
let rafHandle: number | null = null

const effectiveRadius = computed(() => {
  const { width, height } = boxSize.value
  if (!width || !height) return props.radius
  return Math.min(props.radius, width / 2, height / 2)
})

function buildDisplacementMap(width: number, height: number) {
  const w = Math.max(16, Math.round(width))
  const h = Math.max(16, Math.round(height))
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const img = ctx.createImageData(w, h)
  const data = img.data
  const r = Math.min(props.radius, w / 2, h / 2)
  const bevel = Math.max(2, Math.min(props.bevelDepth, Math.min(w, h) / 2))
  const halfW = w / 2 - r
  const halfH = h / 2 - r

  for (let y = 0; y < h; y++) {
    const py = y + 0.5 - h / 2
    const qy = Math.abs(py) - halfH
    for (let x = 0; x < w; x++) {
      const px = x + 0.5 - w / 2
      const qx = Math.abs(px) - halfW

      const mx = Math.max(qx, 0)
      const my = Math.max(qy, 0)
      const outside = Math.hypot(mx, my)
      const inside = Math.min(Math.max(qx, qy), 0)
      const sdf = outside + inside - r

      let red = 128
      let green = 128

      if (sdf <= 0 && sdf > -bevel) {
        const edgeRatio = (bevel + sdf) / bevel
        const curve = Math.sin(edgeRatio * (Math.PI / 2))
        let nx = 0
        let ny = 0
        if (outside > 0.001) {
          nx = (Math.sign(px) * mx) / outside
          ny = (Math.sign(py) * my) / outside
        } else if (qx > qy) {
          nx = Math.sign(px)
        } else {
          ny = Math.sign(py)
        }
        red = Math.round(128 - nx * curve * 127)
        green = Math.round(128 - ny * curve * 127)
      }

      const idx = (y * w + x) * 4
      data[idx] = red
      data[idx + 1] = green
      data[idx + 2] = 128
      data[idx + 3] = 255
    }
  }

  ctx.putImageData(img, 0, 0)
  displacementUrl.value = canvas.toDataURL('image/png')
}

function scheduleRebuild() {
  if (rafHandle !== null) {
    cancelAnimationFrame(rafHandle)
  }
  rafHandle = requestAnimationFrame(() => {
    rafHandle = null
    if (!hostRef.value) return
    const rect = hostRef.value.getBoundingClientRect()
    if (rect.width > 0 && rect.height > 0) {
      boxSize.value = { width: rect.width, height: rect.height }
      buildDisplacementMap(rect.width, rect.height)
    }
  })
}

function handlePointerMove(event: PointerEvent) {
  if (!props.interactive || !hostRef.value) return
  const rect = hostRef.value.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  pointer.value = {
    x: ((event.clientX - rect.left) / rect.width) * 100,
    y: ((event.clientY - rect.top) / rect.height) * 100,
    active: true,
  }
}

function handlePointerLeave() {
  pointer.value.active = false
}

const backdropStyle = computed(() => {
  const blurPx = Math.max(0, props.frost)
  if (isChromium && displacementUrl.value) {
    return {
      backdropFilter: `url(#${filterId}) saturate(1.75) brightness(1.03)`,
      WebkitBackdropFilter: `url(#${filterId}) saturate(1.75) brightness(1.03)`,
      backgroundColor: `rgba(255, 255, 255, ${props.tint})`,
    }
  }
  return {
    backdropFilter: `blur(${blurPx + 8}px) saturate(175%)`,
    WebkitBackdropFilter: `blur(${blurPx + 8}px) saturate(175%)`,
    backgroundColor: `rgba(255, 255, 255, ${Math.min(0.86, props.tint + 0.16)})`,
  }
})

const shellStyle = computed(() => ({
  borderRadius: `${effectiveRadius.value}px`,
  '--lg-mx': `${pointer.value.x}%`,
  '--lg-my': `${pointer.value.y}%`,
}))

watch(
  () => [props.radius, props.bevelDepth],
  () => scheduleRebuild(),
)

onMounted(() => {
  scheduleRebuild()
  if (hostRef.value && typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => scheduleRebuild())
    resizeObserver.observe(hostRef.value)
  }
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
  if (rafHandle !== null) {
    cancelAnimationFrame(rafHandle)
  }
})
</script>

<template>
  <component
    :is="tag"
    ref="hostRef"
    class="liquid-glass-shell"
    :class="{ 'is-pointer-active': pointer.active }"
    :style="shellStyle"
    @pointermove="handlePointerMove"
    @pointerleave="handlePointerLeave"
  >
    <svg
      v-if="displacementUrl && boxSize.width > 0"
      class="liquid-glass-svg"
      aria-hidden="true"
      width="0"
      height="0"
    >
      <defs>
        <filter
          :id="filterId"
          x="0%"
          y="0%"
          width="100%"
          height="100%"
          color-interpolation-filters="sRGB"
        >
          <feImage
            :href="displacementUrl"
            result="dispMap"
            x="0"
            y="0"
            :width="boxSize.width"
            :height="boxSize.height"
            preserveAspectRatio="none"
          />

          <template v-if="aberration > 0">
            <feDisplacementMap
              in="SourceGraphic"
              in2="dispMap"
              :scale="scale + aberration * 4"
              xChannelSelector="R"
              yChannelSelector="G"
              result="dispR"
            />
            <feColorMatrix
              in="dispR"
              type="matrix"
              values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"
              result="redOnly"
            />

            <feDisplacementMap
              in="SourceGraphic"
              in2="dispMap"
              :scale="scale + aberration * 1.5"
              xChannelSelector="R"
              yChannelSelector="G"
              result="dispG"
            />
            <feColorMatrix
              in="dispG"
              type="matrix"
              values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0"
              result="greenOnly"
            />

            <feDisplacementMap
              in="SourceGraphic"
              in2="dispMap"
              :scale="scale"
              xChannelSelector="R"
              yChannelSelector="G"
              result="dispB"
            />
            <feColorMatrix
              in="dispB"
              type="matrix"
              values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0"
              result="blueOnly"
            />

            <feBlend in="redOnly" in2="greenOnly" mode="screen" result="rgBlend" />
            <feBlend in="rgBlend" in2="blueOnly" mode="screen" result="refracted" />
          </template>
          <template v-else>
            <feDisplacementMap
              in="SourceGraphic"
              in2="dispMap"
              :scale="scale"
              xChannelSelector="R"
              yChannelSelector="G"
              result="refracted"
            />
          </template>

          <feGaussianBlur
            in="refracted"
            :stdDeviation="Math.max(0, frost * 0.25)"
          />
        </filter>
      </defs>
    </svg>

    <div
      class="liquid-glass-backdrop"
      :style="{ ...backdropStyle, borderRadius: `${effectiveRadius}px` }"
      aria-hidden="true"
    />
    <div
      class="liquid-glass-specular"
      :style="{ borderRadius: `${effectiveRadius}px` }"
      aria-hidden="true"
    />
    <div class="liquid-glass-content">
      <slot />
    </div>
  </component>
</template>

<style scoped>
.liquid-glass-shell {
  position: relative;
  border: 1px solid rgba(255, 255, 255, 0.88);
  box-shadow:
    0 18px 42px -18px rgba(14, 58, 109, 0.16),
    0 2px 10px -2px rgba(15, 23, 42, 0.05),
    inset 0 1.5px 1px rgba(255, 255, 255, 0.96),
    inset 0 -1px 1px rgba(148, 184, 224, 0.22);
  transition: box-shadow 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 220ms ease;
}

.liquid-glass-svg {
  position: absolute;
  width: 0;
  height: 0;
  pointer-events: none;
}

.liquid-glass-backdrop {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
}

.liquid-glass-specular {
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background: radial-gradient(
    420px circle at var(--lg-mx, 50%) var(--lg-my, 50%),
    rgba(255, 255, 255, 0.48) 0%,
    rgba(255, 255, 255, 0.12) 38%,
    transparent 70%
  );
  opacity: 0.45;
  transition: opacity 220ms ease;
}

.liquid-glass-shell.is-pointer-active .liquid-glass-specular {
  opacity: 0.95;
}

.liquid-glass-content {
  position: relative;
  z-index: 2;
}

@media (prefers-reduced-transparency: reduce) {
  .liquid-glass-backdrop {
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    background-color: rgba(255, 255, 255, 0.97) !important;
  }
}
</style>
