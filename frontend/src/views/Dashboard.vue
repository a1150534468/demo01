<template>
  <div class="screen">
    <!-- 标题栏 -->
    <header class="screen-header">
      <div class="header-left">{{ currentTime }}</div>
      <div class="header-title">销售数据可视化大屏</div>
      <div class="header-right">
        <!-- 查询类型切换 -->
        <el-radio-group v-model="periodType" size="small" style="margin-right:8px;" @change="onPeriodTypeChange">
          <el-radio-button value="month">月度</el-radio-button>
          <el-radio-button value="year">年度</el-radio-button>
          <el-radio-button value="day">日</el-radio-button>
        </el-radio-group>
        <!-- 月份选择：左右滑动 -->
        <div v-if="periodType === 'month'" class="year-nav">
          <el-button size="small" circle @click="prevMonth">
            <span>&lt;</span>
          </el-button>
          <span class="year-display">{{ statValue }}</span>
          <el-button size="small" circle @click="nextMonth">
            <span>&gt;</span>
          </el-button>
        </div>
        <!-- 年份选择：左右滑动 -->
        <div v-else-if="periodType === 'year'" class="year-nav">
          <el-button size="small" circle @click="prevYear">
            <span>&lt;</span>
          </el-button>
          <span class="year-display">{{ statValue }}年</span>
          <el-button size="small" circle @click="nextYear">
            <span>&gt;</span>
          </el-button>
        </div>
        <!-- 日期选择：左右滑动 -->
        <div v-else class="year-nav">
          <el-button size="small" circle @click="prevDay">
            <span>&lt;</span>
          </el-button>
          <span class="year-display">{{ statValue }}</span>
          <el-button size="small" circle @click="nextDay">
            <span>&gt;</span>
          </el-button>
        </div>
      </div>
    </header>

    <!-- KPI 卡片 -->
    <section class="kpi-row">
      <div class="kpi-card" v-for="k in kpiCards" :key="k.label">
        <div class="kpi-value" :style="{color: k.color}">{{ k.value }}</div>
        <div class="kpi-label">{{ k.label }}</div>
        <div class="kpi-bar" :style="{background: k.color + '33'}">
          <div class="kpi-bar-fill" :style="{width: k.pct + '%', background: k.color}" />
        </div>
      </div>
    </section>

    <!-- 三列图表 -->
    <section class="chart-row">
      <!-- 左：Top10 横向柱状图 -->
      <div class="chart-panel">
        <div class="panel-title">{{ periodLabel }} 销售量 Top10</div>
        <div ref="barEl" class="chart-body" />
      </div>

      <!-- 中：品牌销售占比饼图 -->
      <div class="chart-panel">
        <div class="panel-title">{{ periodLabel }} 品牌销售量占比</div>
        <div ref="pieEl" class="chart-body" />
      </div>

      <!-- 右：发布人趋势折线图 -->
      <div class="chart-panel">
        <div class="panel-title">
          Top 10 发布人月度销售金额趋势
          <!-- 月份范围滑动 -->
          <div class="trend-nav">
            <el-button size="small" circle @click="prevTrendRange">
              <span>&lt;</span>
            </el-button>
            <span class="trend-range">{{ trendStartMonth }} ~ {{ trendEndMonth }}</span>
            <el-button size="small" circle @click="nextTrendRange">
              <span>&gt;</span>
            </el-button>
          </div>
        </div>
        <div ref="lineEl" class="chart-body" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'

// ── 时钟 ──────────────────────────────────────────────
const currentTime = ref('')
let clockTimer = null
function updateClock() {
  const d = new Date()
  currentTime.value = d.toLocaleString('zh-CN', { hour12: false })
}

// ── 周期选择 ──────────────────────────────────────────────
const periodType = ref('month')   // 'month' | 'year' | 'day'
const statValue  = ref('')

const periodLabel = computed(() => statValue.value || '—')

// ── 趋势图月份范围 ──────────────────────────────────────
const trendEndMonth   = ref('')
const trendStartMonth = ref('')
const TREND_RANGE_MONTHS = 6 // 默认显示6个月

function initTrendRange() {
  const now = new Date()
  const endYear  = now.getFullYear()
  const endMonth = now.getMonth() + 1

  // 计算起始月份：往前推 TREND_RANGE_MONTHS - 1 个月
  let startYear  = endYear
  let startMonth = endMonth - (TREND_RANGE_MONTHS - 1)
  if (startMonth <= 0) {
    startMonth += 12
    startYear -= 1
  }

  trendEndMonth.value   = `${endYear}-${String(endMonth).padStart(2, '0')}`
  trendStartMonth.value = `${startYear}-${String(startMonth).padStart(2, '0')}`
}

function prevTrendRange() {
  const [sy, sm] = trendStartMonth.value.split('-').map(Number)
  // 往前推 TREND_RANGE_MONTHS 个月
  let newYear  = sy
  let newMonth = sm - TREND_RANGE_MONTHS
  if (newMonth <= 0) {
    newMonth += 12
    newYear -= 1
  }
  // 不早于 2020-01
  if (newYear < 2020) return

  trendStartMonth.value = `${newYear}-${String(newMonth).padStart(2, '0')}`

  const endYear  = newYear + Math.floor((newMonth + TREND_RANGE_MONTHS - 1) / 12)
  const endM     = ((newMonth + TREND_RANGE_MONTHS - 1) % 12) + 1
  trendEndMonth.value   = `${endYear}-${String(endM).padStart(2, '0')}`

  loadTrend()
}

function nextTrendRange() {
  const now = new Date()
  const currentYear  = now.getFullYear()
  const currentMonth = now.getMonth() + 1

  // 计算新的结束月份
  const [ey, em] = trendEndMonth.value.split('-').map(Number)
  let newEndYear  = ey
  let newEndMonth = em + TREND_RANGE_MONTHS
  if (newEndMonth > 12) {
    newEndMonth -= 12
    newEndYear += 1
  }

  // 不超过当前月份
  if (newEndYear > currentYear || (newEndYear === currentYear && newEndMonth > currentMonth)) {
    return
  }

  trendEndMonth.value = `${newEndYear}-${String(newEndMonth).padStart(2, '0')}`

  const startYear  = newEndYear
  const startM     = newEndMonth - (TREND_RANGE_MONTHS - 1)
  let startMonth   = startM
  let startYearAdj = startYear
  if (startMonth <= 0) {
    startMonth += 12
    startYearAdj -= 1
  }
  trendStartMonth.value = `${startYearAdj}-${String(startMonth).padStart(2, '0')}`

  loadTrend()
}

function initDefaults() {
  const d = new Date()
  if (periodType.value === 'month') {
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  } else if (periodType.value === 'year') {
    statValue.value = `${d.getFullYear()}`
  } else {
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  }
  // 初始化趋势图月份范围
  initTrendRange()
}

function onPeriodTypeChange(newType) {
  const d = new Date()
  if (newType === 'month') {
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  } else if (newType === 'year') {
    statValue.value = `${d.getFullYear()}`
  } else {
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  }
  loadAll()
}

// ── 年份滑动切换（限制不能超过当前年份） ──────────────────────────────────
function prevYear() {
  statValue.value = String(parseInt(statValue.value) - 1)
  loadAll()
}
function nextYear() {
  const currentYear = new Date().getFullYear()
  if (parseInt(statValue.value) < currentYear) {
    statValue.value = String(parseInt(statValue.value) + 1)
    loadAll()
  }
}

// ── 月份滑动切换（限制不能超过当前月份） ──────────────────────────────────
function prevMonth() {
  const [y, m] = statValue.value.split('-').map(Number)
  const d = new Date(y, m - 2, 1) // 上个月
  statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  loadAll()
}
function nextMonth() {
  const now = new Date()
  const currentYear = now.getFullYear()
  const currentMonth = now.getMonth() + 1
  const [y, m] = statValue.value.split('-').map(Number)
  // 如果当前选中的不是今年最后一个月，可以继续翻
  if (y < currentYear || (y === currentYear && m < currentMonth)) {
    const d = new Date(y, m, 1) // 下个月
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
    loadAll()
  }
}

// ── 日期滑动切换（限制不能超过今天） ──────────────────────────────────
function prevDay() {
  const d = new Date(statValue.value)
  d.setDate(d.getDate() - 1)
  statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  loadAll()
}
function nextDay() {
  const now = new Date()
  now.setHours(0, 0, 0, 0)
  const currentDate = now.toISOString().split('T')[0]
  if (statValue.value < currentDate) {
    const d = new Date(statValue.value)
    d.setDate(d.getDate() + 1)
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
    loadAll()
  }
}

function buildBody() {
  return { queryType: periodType.value === 'month' ? 'yearMonth' : periodType.value, statValue: statValue.value }
}

// ── KPI ──────────────────────────────────────────────
const kpiRaw = ref({ totalOrders: 0, totalAmount: 0, top100Orders: 0, top100Amount: 0 })
const kpiCards = computed(() => {
  const d = kpiRaw.value
  const toW = v => v ? (v / 1000000).toFixed(2) + ' 万' : '0.00 万'
  return [
    { label: '当期总订单数',   value: (d.totalOrders    || 0).toLocaleString(), color: '#00d4ff', pct: 100 },
    { label: '当期总销售额',   value: '¥ ' + toW(d.totalAmount),                color: '#ffd700', pct: 100 },
    { label: 'Top100 订单数', value: (d.top100Orders   || 0).toLocaleString(), color: '#00ff88', pct: d.totalOrders ? Math.round(d.top100Orders / d.totalOrders * 100) : 0 },
    { label: 'Top100 销售额', value: '¥ ' + toW(d.top100Amount),              color: '#ff6b6b', pct: d.totalAmount ? Math.round(d.top100Amount / d.totalAmount * 100) : 0 },
  ]
})

// ── 防重 ──────────────────────────────────────────────
const kpiLoading = ref(false)
const top100Loading = ref(false)
const brandLoading = ref(false)

async function loadKpi() {
  if (kpiLoading.value) return
  kpiLoading.value = true
  try {
    const res = await axios.post('/api/stat/kpi', buildBody())
    if (res.data.code === 200) kpiRaw.value = res.data.data
  } finally {
    kpiLoading.value = false
  }
}

// ── ECharts 实例 ──────────────────────────────────────
const barEl  = ref(null)
const pieEl  = ref(null)
const lineEl = ref(null)
let barChart = null, pieChart = null, lineChart = null

const BASE_OPTS = {
  backgroundColor: 'transparent',
  textStyle: { color: '#c8d3e6' }
}

// ── Top10 柱状图 ──────────────────────────────────────
async function loadTop10() {
  if (top100Loading.value) return
  top100Loading.value = true
  try {
    const res = await axios.post('/api/stat/top100', buildBody())
    if (res.data.code !== 200) return
    const top10 = res.data.data.slice(0, 10).reverse()
    barChart.setOption({
      ...BASE_OPTS,
      grid: { left: 110, right: 24, top: 16, bottom: 24 },
      tooltip: {
        trigger: 'axis',
        formatter: p => `${p[0].name}<br/>订单数：<b>${p[0].value}</b>`
      },
      xAxis: { type: 'value', axisLabel: { color: '#8fa8c8' }, splitLine: { lineStyle: { color: '#1e3a5f' } } },
      yAxis: {
        type: 'category',
        data: top10.map(d => `${d.brand} ${d.model}`),
        axisLabel: { color: '#c8d3e6', fontSize: 11 }
      },
      series: [{
        type: 'bar',
        data: top10.map(d => d.monthlyOrderCount),
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#0f4c75' },
            { offset: 1, color: '#00d4ff' }
          ])
        },
        label: { show: true, position: 'right', color: '#c8d3e6', fontSize: 11 },
        barMaxWidth: 18
      }]
    }, true)
  } finally {
    top100Loading.value = false
  }
}

// ── 品牌占比饼图 ──────────────────────────────────────
const BRAND_COLORS = ['#00d4ff','#ffd700','#00ff88','#ff6b6b','#c77dff','#ff9f43','#48dbfb','#ff6b81']

async function loadPie() {
  if (brandLoading.value) return
  brandLoading.value = true
  try {
    const res = await axios.post('/api/stat/brand', buildBody())
    if (res.data.code !== 200) return
    const data = res.data.data
    pieChart.setOption({
      ...BASE_OPTS,
      tooltip: {
        trigger: 'item',
        formatter: p => `${p.name}<br/>订单数：${p.value}（${p.percent}%）`
      },
      legend: {
        orient: 'vertical', right: 8, top: 'center',
        textStyle: { color: '#c8d3e6', fontSize: 11 },
        itemWidth: 10, itemHeight: 10
      },
      series: [{
        type: 'pie',
        radius: ['38%', '62%'],
        center: ['40%', '50%'],
        data: data.map((d, i) => ({
          name: d.brand,
          value: d.orderCount,
          itemStyle: { color: BRAND_COLORS[i % BRAND_COLORS.length] }
        })),
        label: { show: false },
        emphasis: {
          label: { show: true, fontSize: 13, color: '#fff', fontWeight: 'bold' },
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' }
        }
      }]
    }, true)
  } finally {
    brandLoading.value = false
  }
}

// ── 发布人趋势折线图 ──────────────────────────────────
const trendLoading = ref(false)
const LINE_COLORS = ['#00d4ff','#ffd700','#00ff88','#ff6b6b','#c77dff','#ff9f43','#48dbfb','#ff6b81','#ff6b6b','#c77dff']

async function loadTrend() {
  if (trendLoading.value) return
  trendLoading.value = true
  try {
    const res = await axios.post('/api/stat/publisher/auto-trend', {
      limit: 10,
      startMonth: trendStartMonth.value,
      endMonth: trendEndMonth.value
    })
    if (res.data.code === 200) renderLine(res.data.data)
    else ElMessage.error(res.data.message)
  } finally {
    trendLoading.value = false
  }
}

function renderLine(data) {
  const series = (data.series || []).map((s, i) => ({
    name: s.name,
    type: 'line',
    smooth: true,
    symbol: 'circle',
    symbolSize: 5,
    color: LINE_COLORS[i % LINE_COLORS.length],
    data: s.data.map(v => (Number(v) / 100).toFixed(2)),
    lineStyle: { width: 2 },
    areaStyle: { opacity: 0.08 }
  }))
  lineChart.setOption({
    ...BASE_OPTS,
    grid: { left: 56, right: 16, top: 36, bottom: 28 },
    tooltip: {
      trigger: 'axis',
      formatter(params) {
        let html = `<b>${params[0]?.axisValue}</b><br/>`
        params.forEach(p => {
          html += `${p.marker}${p.seriesName}：¥${Number(p.value).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}<br/>`
        })
        return html
      }
    },
    legend: { top: 4, textStyle: { color: '#c8d3e6', fontSize: 11 }, itemWidth: 12, itemHeight: 4 },
    xAxis: { type: 'category', data: data.months || [], axisLabel: { color: '#8fa8c8', fontSize: 11 }, boundaryGap: false, axisLine: { lineStyle: { color: '#1e3a5f' } } },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#8fa8c8', fontSize: 11, formatter: v => v >= 10000 ? (v / 10000).toFixed(0) + 'w' : v },
      splitLine: { lineStyle: { color: '#1e3a5f' } }
    },
    series
  }, true)
}

// ── 加载全部 ──────────────────────────────────────────
async function loadAll() {
  await Promise.all([loadKpi(), loadTop10(), loadPie(), loadTrend()])
}

// ── resize ────────────────────────────────────────────
function onResize() {
  barChart?.resize()
  pieChart?.resize()
  lineChart?.resize()
}

onMounted(() => {
  initDefaults()
  updateClock()
  clockTimer = setInterval(updateClock, 1000)

  barChart  = echarts.init(barEl.value,  'dark')
  pieChart  = echarts.init(pieEl.value,  'dark')
  lineChart = echarts.init(lineEl.value, 'dark')

  loadAll()
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  clearInterval(clockTimer)
  window.removeEventListener('resize', onResize)
  barChart?.dispose()
  pieChart?.dispose()
  lineChart?.dispose()
})
</script>

<style scoped>
.screen {
  width: 100vw;
  min-height: 100vh;
  background: #020d1f;
  background-image:
    radial-gradient(ellipse at 20% 0%, #0a2a4a 0%, transparent 60%),
    radial-gradient(ellipse at 80% 0%, #0a1e3a 0%, transparent 60%);
  color: #c8d3e6;
  display: flex;
  flex-direction: column;
  padding: 0 20px 20px;
  box-sizing: border-box;
}

/* 标题栏 */
.screen-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
  border-bottom: 1px solid #0d3a6e;
  flex-shrink: 0;
  background: linear-gradient(180deg, #061428 0%, transparent 100%);
}
.header-title {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 4px;
  background: linear-gradient(90deg, #00d4ff, #ffffff, #00d4ff);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  text-shadow: none;
}
.header-left, .header-right {
  font-size: 13px;
  color: #6b8cae;
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 200px;
}
.header-right { justify-content: flex-end; }

/* KPI */
.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin: 16px 0;
  flex-shrink: 0;
}
.kpi-card {
  background: linear-gradient(135deg, #061428 0%, #0a1e3a 100%);
  border: 1px solid #0d3a6e;
  border-radius: 6px;
  padding: 14px 18px;
  position: relative;
  overflow: hidden;
}
.kpi-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: var(--kpi-color, #00d4ff);
}
.kpi-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: 1px;
}
.kpi-label {
  font-size: 12px;
  color: #6b8cae;
  margin-top: 4px;
}
.kpi-bar {
  height: 4px;
  border-radius: 2px;
  margin-top: 10px;
  overflow: hidden;
}
.kpi-bar-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.8s ease;
}

/* 图表区 */
.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 14px;
  flex: 1;
  min-height: 0;
}
.chart-panel {
  background: linear-gradient(135deg, #061428 0%, #0a1e3a 100%);
  border: 1px solid #0d3a6e;
  border-radius: 6px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  min-height: 360px;
  position: relative;
}
.chart-panel::after {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, #00d4ff44, #00d4ff, #00d4ff44);
}
.panel-title {
  font-size: 13px;
  font-weight: 600;
  color: #9bb8d4;
  letter-spacing: 1px;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
.chart-body {
  flex: 1;
  min-height: 0;
}

/* 滑动导航 */
.year-nav {
  display: flex;
  align-items: center;
  gap: 6px;
}
.year-display {
  font-size: 13px;
  font-weight: 600;
  color: #00d4ff;
  min-width: 60px;
  text-align: center;
}

/* 趋势图月份范围导航 */
.trend-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
  font-size: 11px;
}
.trend-range {
  color: #ffd700;
  font-weight: 600;
  min-width: 120px;
  text-align: center;
}
</style>
