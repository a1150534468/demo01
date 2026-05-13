<template>
  <el-card>
    <template #header>
      <div style="display:flex;align-items:center;gap:12px;">
        <span style="font-size:16px;font-weight:600;">月度销售量 Top100</span>
        <!-- 查询类型切换 -->
        <el-radio-group v-model="periodType" size="small" style="margin-right:8px;" @change="onPeriodTypeChange">
          <el-radio-button value="month">月度</el-radio-button>
          <el-radio-button value="year">年度</el-radio-button>
          <el-radio-button value="day">日</el-radio-button>
        </el-radio-group>
        <!-- 月份选择 -->
        <el-date-picker
          v-if="periodType === 'month'"
          v-model="statValue"
          type="month"
          placeholder="选择月份"
          format="YYYY-MM"
          value-format="YYYY-MM"
          size="small"
          style="width:150px;"
          @change="fetchData"
        />
        <!-- 年份选择 -->
        <el-date-picker
          v-else-if="periodType === 'year'"
          v-model="statValue"
          type="year"
          format="YYYY"
          value-format="YYYY"
          size="small"
          style="width:120px;"
          @change="fetchData"
        />
        <!-- 日期选择 -->
        <el-date-picker
          v-else
          v-model="statValue"
          type="date"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          size="small"
          style="width:160px;"
          @change="fetchData"
        />
        <el-button type="primary" :loading="loading" @click="fetchData">查询</el-button>
      </div>
    </template>

    <el-table
      :data="tableData"
      v-loading="loading"
      stripe
      border
      style="width:100%;"
      height="calc(100vh - 180px)"
    >
      <el-table-column label="排名" prop="rank" width="70" align="center">
        <template #default="{ row }">
          <el-tag
            :type="row.rank <= 3 ? (row.rank === 1 ? 'danger' : row.rank === 2 ? 'warning' : 'success') : 'info'"
            size="small"
          >{{ row.rank }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="品牌" prop="brand" width="100" />
      <el-table-column label="型号" prop="model" width="160" />
      <el-table-column label="描述" prop="description" min-width="160" show-overflow-tooltip />
      <el-table-column label="当月订单数" prop="monthlyOrderCount" width="120" align="right" sortable>
        <template #default="{ row }">
          <span style="font-weight:600;color:#409eff;">{{ row.monthlyOrderCount }}</span>
        </template>
      </el-table-column>
      <el-table-column label="当月销售额（元）" width="160" align="right" sortable
        :sort-method="(a, b) => a.monthlyTotalAmount - b.monthlyTotalAmount">
        <template #default="{ row }">
          ¥{{ toYuan(row.monthlyTotalAmount) }}
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const periodType  = ref('month')  // 'month' | 'year' | 'day'
const statValue   = ref('')
const tableData   = ref([])
const loading     = ref(false)

function toYuan(fen) {
  if (fen == null) return '0.00'
  return (fen / 100).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function onPeriodTypeChange() {
  // 切换类型时重置默认值
  const d = new Date(2024, 0)
  if (periodType.value === 'month') {
    statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  } else if (periodType.value === 'year') {
    statValue.value = `${d.getFullYear()}`
  } else {
    statValue.value = `${d.getFullYear()}-01-01`
  }
  fetchData()
}

function buildBody() {
  return {
    queryType: periodType.value === 'month' ? 'yearMonth' : periodType.value,
    statValue: statValue.value
  }
}

async function fetchData() {
  if (!statValue.value) {
    ElMessage.warning('请先选择查询周期')
    return
  }
  // 防重
  if (loading.value) return
  loading.value = true
  try {
    const res = await axios.post('/api/stat/top100', buildBody())
    if (res.data.code === 200) {
      tableData.value = res.data.data
    } else {
      ElMessage.error(res.data.message)
    }
  } catch (e) {
    ElMessage.error('请求失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  // 默认加载 2024-01
  const d = new Date(2024, 0)
  statValue.value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  fetchData()
})
</script>
