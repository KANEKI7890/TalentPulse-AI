<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const title = computed(() => (route.meta.title as string) || '功能模块')
const phase = computed(() => (route.meta.phase as string) || '后续阶段')
</script>

<template>
  <el-card shadow="never" style="border-radius: 12px">
    <el-empty :description="`「${title}」界面将在 ${phase} 里程碑实现，当前权限守卫与菜单路由已就绪。`" />
  </el-card>
</template>
