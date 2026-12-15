<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = withDefaults(
  defineProps<{
    option: echarts.EChartsCoreOption
    height?: string
    loading?: boolean
  }>(),
  {
    height: '320px',
    loading: false,
  },
)

const emit = defineEmits<{
  chartClick: [params: echarts.ECElementEvent]
}>()

const containerRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null

function syncLoadingState() {
  if (!chart) return
  if (props.loading) {
    chart.showLoading('default', {
      text: '加载图表...',
      color: '#1d4ed8',
      textColor: '#52525b',
      maskColor: 'rgba(255, 255, 255, 0.72)',
    })
  } else {
    chart.hideLoading()
  }
}

onMounted(() => {
  if (!containerRef.value) return
  chart = echarts.init(containerRef.value)
  chart.setOption(props.option, true)
  syncLoadingState()
  chart.on('click', (params) => {
    emit('chartClick', params)
  })

  resizeObserver = new ResizeObserver(() => {
    chart?.resize()
  })
  resizeObserver.observe(containerRef.value)
})

watch(
  () => props.option,
  (nextOption) => {
    if (chart && nextOption) {
      chart.setOption(nextOption, true)
    }
  },
  { deep: true },
)

watch(
  () => props.loading,
  () => {
    syncLoadingState()
  },
)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div
    ref="containerRef"
    class="echart-box"
    :style="{ height: props.height }"
  />
</template>

<style scoped>
.echart-box {
  width: 100%;
  min-height: 180px;
}
</style>
