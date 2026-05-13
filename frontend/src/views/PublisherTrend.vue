<template>
  <el-card>
    <template #header>
      <span style="font-size:16px;font-weight:600;">发布人月度销售金额趋势</span>
    </template>

    <!-- 查询条件 -->
    <el-form inline style="margin-bottom:16px;">
      <el-form-item label="发布人">
        <el-select
          v-model="selectedPublishers"
          multiple
          filterable
          remote
          reserve-keyword
          placeholder="搜索发布人姓名"
          :remote-method="searchPublisher"
          :loading="searchLoading"
          style="width:340px;"
          :max-collapse-tags="5"
        >
          <el-option
            v-for="p in publisherOptions"
            :key="p.id"
            :label="p.realName"
            :value="p.id"
            :disabled="selectedPublishers.length >= 5 && !selectedPublishers.includes(p.id)"
          />
        </el-select>
        <span style="margin-left:8px;color:#909399;font-size:12px;">最多 5 人</span>
      </el-form-item>
      <el-form-item label="月份范围">
        <el-date-picker
          v-model="monthRange"
          type="monthrange"
          range-separator="至"
          start-placeholder="开始月份"
          end-placeholder="结束月份"
          format="YYYY-MM"
          value-format="YYYY-MM"
          style="width:260px;"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="chartLoading" @click="fetchTrend">查询</el-button>
      </el-form-item>
    </el-form>

    <!-- ECharts 图表 -->
    <div ref="chartEl" style="width:100%;height:500px;" />
  </el-card>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const selectedPublishers = ref([])
const publisherOptions = ref([])
const monthRange = ref([])
const searchLoading = ref(false)
const chartLoading = ref(false)
const chartEl = ref(null)
let chart = null

const COLORS = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de']

async function searchPublisher(keyword) {
  if (!keyword) return
  searchLoading.value = true
  try {
    const res = await axios.get('/api/publisher/search', { params: { keyword } })
    if (res.data.code === 200) {
      // 保留已选中的项，合并搜索结果
      const existingSelected = publisherOptions.value.filter(p => selectedPublishers.value.includes(p.id))
      const newOptions = res.data.data.filter(p => !existingSelected.find(e => e.id === p.id))
      publisherOptions.value = [...existingSelected, ...newOptions]
    }
  } finally {
    searchLoading.value = false
  }
}

async function fetchTrend() {
  if (selectedPublishers.value.length === 0) {
    ElMessage.warning('请至少选择 1 位发布人')
    return
  }
  if (!monthRange.value || monthRange.value.length < 2) {
    ElMessage.warning('请选择月份范围')
    return
  }
  chartLoading.value = true
  try {
    const res = await axios.post('/api/stat/publisher/trend', {
      publisherIds: selectedPublishers.value,
      startMonth: monthRange.value[0],
      endMonth: monthRange.value[1]
    })
    if (res.data.code === 200) {
      renderChart(res.data.data)
    } else {
      ElMessage.error(res.data.message)
    }
  } catch (e) {
    ElMessage.error('请求失败')
  } finally {
    chartLoading.value = false
  }
}

function renderChart(data) {
  const series = data.series.map((s, i) => ({
    name: s.name,
    type: 'line',
    smooth: true,
    symbol: 'circle',
    symbolSize: 6,
    color: COLORS[i % COLORS.length],
    data: s.data.map(v => (v / 100).toFixed(2))
  }))

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      formatter(params) {
        let html = `<b>${params[0].axisValue}</b><br/>`
        params.forEach(p => {
          html += `${p.marker}${p.seriesName}：¥${Number(p.value).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}<br/>`
        })
        return html
      }
    },
    legend: { data: data.series.map(s => s.name), top: 8 },
    grid: { left: 60, right: 20, top: 48, bottom: 40 },
    xAxis: { type: 'category', data: data.months, boundaryGap: false },
    yAxis: {
      type: 'value',
      name: '销售额（元）',
      axisLabel: {
        formatter: v => v >= 10000 ? (v / 10000).toFixed(1) + 'w' : v
      }
    },
    series
  }, true)
}

onMounted(() => {
  chart = echarts.init(chartEl.value)
  window.addEventListener('resize', () => chart.resize())

  // 默认月份范围：近 6 个月
  const end = new Date()
  const start = new Date()
  start.setMonth(start.getMonth() - 5)
  const fmt = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  monthRange.value = [fmt(start), fmt(end)]
})

onBeforeUnmount(() => {
  chart && chart.dispose()
})
</script>
