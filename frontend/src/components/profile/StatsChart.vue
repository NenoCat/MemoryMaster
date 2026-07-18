<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>学习统计</span>
        <el-radio-group v-model="localPeriod" size="small" @change="handlePeriodChange">
          <el-radio-button value="daily">日统计</el-radio-button>
          <el-radio-button value="weekly">周统计</el-radio-button>
        </el-radio-group>
      </div>
    </template>

    <div class="stats-chart" v-loading="chartLoading">
      <!-- 无数据空状态 -->
      <el-empty
        v-if="!chartLoading && isEmpty"
        description="暂无学习数据，快去训练吧！"
        :image-size="80"
      />
      <!-- ECharts 容器 -->
      <div v-else ref="chartRef" class="chart-container"></div>
    </div>

    <!-- 摘要统计 -->
    <div class="stats-summary" v-if="!isEmpty">
      <div class="stat-item">
        <span class="stat-value">{{ totalQuestions }}</span>
        <span class="stat-label">总题数</span>
      </div>
      <div class="stat-item">
        <span class="stat-value text-success">{{ avgCorrectRate }}%</span>
        <span class="stat-label">平均正确率</span>
      </div>
      <div class="stat-item">
        <span class="stat-value text-primary">{{ avgScore }}</span>
        <span class="stat-label">平均得分</span>
      </div>
      <div class="stat-item">
        <span class="stat-value text-warning">{{ activeDays }}</span>
        <span class="stat-label">学习天数</span>
      </div>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed, nextTick } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  GridComponent,
  LegendComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { profileApi, type ChartDataPoint } from '@/api/profile'

// 按需注册 ECharts 组件
echarts.use([
  BarChart,
  LineChart,
  TitleComponent,
  TooltipComponent,
  GridComponent,
  LegendComponent,
  CanvasRenderer,
])

const props = defineProps<{
  period?: string
  loading?: boolean
}>()

const emit = defineEmits<{
  'update:period': [value: string]
}>()

const localPeriod = ref<'daily' | 'weekly'>((props.period as 'daily' | 'weekly') || 'daily')
const chartRef = ref<HTMLElement | null>(null)
const chartLoading = ref(false)
const chartData = ref<ChartDataPoint[]>([])

let chartInstance: echarts.ECharts | null = null

// ------------------------------------------------------------------ //
// 计算属性 - 摘要统计
// ------------------------------------------------------------------ //

const isEmpty = computed(() => chartData.value.every((d) => d.question_count === 0))

const totalQuestions = computed(() =>
  chartData.value.reduce((sum, d) => sum + d.question_count, 0),
)

const avgCorrectRate = computed(() => {
  const active = chartData.value.filter((d) => d.question_count > 0)
  if (!active.length) return 0
  return Math.round(active.reduce((sum, d) => sum + d.correct_rate, 0) / active.length)
})

const avgScore = computed(() => {
  const active = chartData.value.filter((d) => d.question_count > 0)
  if (!active.length) return 0
  return (active.reduce((sum, d) => sum + d.avg_score, 0) / active.length).toFixed(1)
})

const activeDays = computed(() => chartData.value.filter((d) => d.question_count > 0).length)

// ------------------------------------------------------------------ //
// 图表配置生成
// ------------------------------------------------------------------ //

const buildChartOption = (data: ChartDataPoint[], period: 'daily' | 'weekly') => {
  const labels = data.map((d) =>
    period === 'weekly' ? (d.week_label || d.date) : d.date.slice(5), // "05/27"
  )
  const questionCounts = data.map((d) => d.question_count)
  const correctRates = data.map((d) => d.correct_rate)
  const avgScores = data.map((d) => d.avg_score)

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (params: any[]) => {
        const label = params[0]?.axisValue || ''
        let html = `<div style="font-weight:500;margin-bottom:6px">${label}</div>`
        params.forEach((p) => {
          html += `<div>${p.marker}${p.seriesName}：<b>${p.value ?? '-'}</b>`
          if (p.seriesName === '正确率' || p.seriesName === '平均得分') html += '%'
          html += '</div>'
        })
        return html
      },
    },
    legend: {
      data: ['答题数', '正确率', '平均得分'],
      bottom: 0,
    },
    grid: { top: 20, left: 40, right: 60, bottom: 40, containLabel: false },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: { fontSize: 11, rotate: period === 'weekly' ? 20 : 0 },
    },
    yAxis: [
      {
        type: 'value',
        name: '答题数',
        min: 0,
        axisLabel: { fontSize: 11 },
      },
      {
        type: 'value',
        name: '百分比',
        min: 0,
        max: 100,
        axisLabel: { fontSize: 11, formatter: '{value}%' },
      },
    ],
    series: [
      {
        name: '答题数',
        type: 'bar',
        yAxisIndex: 0,
        data: questionCounts,
        itemStyle: { color: '#409EFF', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 40,
      },
      {
        name: '正确率',
        type: 'line',
        yAxisIndex: 1,
        data: correctRates,
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: { color: '#67C23A', width: 2 },
        itemStyle: { color: '#67C23A' },
        areaStyle: { color: 'rgba(103, 194, 58, 0.08)' },
      },
      {
        name: '平均得分',
        type: 'line',
        yAxisIndex: 1,
        data: avgScores,
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: { color: '#E6A23C', width: 2, type: 'dashed' },
        itemStyle: { color: '#E6A23C' },
      },
    ],
  }
}

// ------------------------------------------------------------------ //
// 数据加载 & 图表渲染
// ------------------------------------------------------------------ //

const loadChartData = async () => {
  chartLoading.value = true
  try {
    const res = await profileApi.getChartStats(localPeriod.value)
    chartData.value = res.data
    await nextTick()
    renderChart()
  } catch (e) {
    console.error('[StatsChart] 加载失败:', e)
  } finally {
    chartLoading.value = false
  }
}

const renderChart = () => {
  if (!chartRef.value || isEmpty.value) return

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  const option = buildChartOption(chartData.value, localPeriod.value)
  chartInstance.setOption(option, true)
}

const handlePeriodChange = (val: string) => {
  emit('update:period', val)
  loadChartData()
}

// 响应式布局
const handleResize = () => chartInstance?.resize()

// ------------------------------------------------------------------ //
// 生命周期
// ------------------------------------------------------------------ //

onMounted(() => {
  loadChartData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  chartInstance = null
})

// 外部 period prop 变化
watch(
  () => props.period,
  (val) => {
    if (val && val !== localPeriod.value) {
      localPeriod.value = val as 'daily' | 'weekly'
      loadChartData()
    }
  },
)
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.stats-chart {
  min-height: 280px;
}

.chart-container {
  width: 100%;
  height: 280px;
}

.stats-summary {
  display: flex;
  justify-content: space-around;
  padding: 16px 0 4px;
  border-top: 1px solid #ebeef5;
  margin-top: 8px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.stat-value {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  line-height: 1;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.text-success {
  color: #67c23a;
}

.text-primary {
  color: #409eff;
}

.text-warning {
  color: #e6a23c;
}
</style>
