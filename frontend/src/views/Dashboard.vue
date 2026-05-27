<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>工作台</h2>
      <p class="subtitle">智能出题系统数据概览</p>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stat-row">
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-card--primary">
          <div class="stat-card__inner">
            <div class="stat-card__info">
              <span class="stat-card__label">题目总数</span>
              <el-statistic :value="stats.total_questions" class="stat-card__value" />
            </div>
            <div class="stat-card__icon">
              <el-icon :size="48"><Collection /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-card--success">
          <div class="stat-card__inner">
            <div class="stat-card__info">
              <span class="stat-card__label">试卷总数</span>
              <el-statistic :value="stats.total_papers" class="stat-card__value" />
            </div>
            <div class="stat-card__icon">
              <el-icon :size="48"><Document /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-card--warning">
          <div class="stat-card__inner">
            <div class="stat-card__info">
              <span class="stat-card__label">知识点数量</span>
              <el-statistic :value="stats.total_knowledge" class="stat-card__value" />
            </div>
            <div class="stat-card__icon">
              <el-icon :size="48"><DataAnalysis /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="chart-row">
      <!-- 学科分布 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>学科题目分布</span>
            </div>
          </template>
          <div v-if="stats.by_subject && stats.by_subject.length" class="chart-container">
            <div
              v-for="item in stats.by_subject"
              :key="item.subject_id"
              class="bar-item"
            >
              <div class="bar-item__label">{{ subjectMap[item.subject_id] || '未知' }}</div>
              <div class="bar-item__track">
                <div
                  class="bar-item__fill"
                  :style="{ width: getPercent(item.count, maxSubject) + '%' }"
                ></div>
              </div>
              <div class="bar-item__count">{{ item.count }}</div>
            </div>
          </div>
          <el-empty v-else description="暂无数据" :image-size="80" />
        </el-card>
      </el-col>

      <!-- 题型分布 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>题型分布</span>
            </div>
          </template>
          <div v-if="stats.by_type && stats.by_type.length" class="chart-container">
            <div
              v-for="item in stats.by_type"
              :key="item.question_type"
              class="bar-item"
            >
              <div class="bar-item__label">{{ typeMap[item.question_type] || item.question_type }}</div>
              <div class="bar-item__track">
                <div
                  class="bar-item__fill bar-item__fill--type"
                  :style="{ width: getPercent(item.count, maxType) + '%' }"
                ></div>
              </div>
              <div class="bar-item__count">{{ item.count }}</div>
            </div>
          </div>
          <el-empty v-else description="暂无数据" :image-size="80" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷操作 -->
    <el-row :gutter="20" class="action-row">
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="router.push('/questions/create')">
          <div class="action-card__inner">
            <el-icon :size="40" color="#409eff"><MagicStick /></el-icon>
            <div class="action-card__text">
              <h4>AI 出题</h4>
              <p>使用人工智能快速生成题目</p>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="router.push('/questions')">
          <div class="action-card__inner">
            <el-icon :size="40" color="#67c23a"><Collection /></el-icon>
            <div class="action-card__text">
              <h4>查看题库</h4>
              <p>浏览和管理已有题目</p>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="action-card" @click="router.push('/papers/build')">
          <div class="action-card__inner">
            <el-icon :size="40" color="#e6a23c"><Edit /></el-icon>
            <div class="action-card__text">
              <h4>智能组卷</h4>
              <p>从题库中组合生成试卷</p>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Collection, Document, DataAnalysis, MagicStick, Edit } from '@element-plus/icons-vue'
import { getDashboardStats } from '../api'

const router = useRouter()

const loading = ref(false)

const stats = reactive({
  total_questions: 0,
  total_papers: 0,
  total_knowledge: 0,
  by_subject: [],
  by_type: [],
})

const subjectMap = {
  1: '数学',
  2: '语文',
  3: '英语',
  4: '科学',
}

const typeMap = {
  choice: '选择题',
  fill_blank: '填空题',
  true_false: '判断题',
  short_answer: '简答题',
  calculation: '计算题',
  application: '应用题',
  reading: '阅读题',
  essay: '作文题',
}

const maxSubject = computed(() => {
  if (!stats.by_subject.length) return 1
  return Math.max(...stats.by_subject.map(i => i.count), 1)
})

const maxType = computed(() => {
  if (!stats.by_type.length) return 1
  return Math.max(...stats.by_type.map(i => i.count), 1)
})

function getPercent(value, max) {
  return Math.round((value / max) * 100)
}

async function fetchStats() {
  loading.value = true
  try {
    const res = await getDashboardStats()
    if (res.data.success) {
      const d = res.data.data
      stats.total_questions = d.total_questions ?? 0
      stats.total_papers = d.total_papers ?? 0
      stats.total_knowledge = d.total_knowledge ?? 0
      stats.by_subject = d.by_subject ?? []
      stats.by_type = d.by_type ?? []
    }
  } catch (e) {
    ElMessage.error('加载统计数据失败：' + (e.response?.data?.message || e.message))
  } finally {
    loading.value = false
  }
}

onMounted(fetchStats)
</script>

<style scoped>
.dashboard {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.subtitle {
  font-size: 14px;
  color: #909399;
}

.stat-row {
  margin-bottom: 20px;
}

.stat-card {
  border-radius: 8px;
}

.stat-card :deep(.el-card__body) {
  padding: 24px;
}

.stat-card__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-card__label {
  display: block;
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-card__value :deep(.el-statistic__number) {
  font-size: 32px;
  font-weight: 700;
}

.stat-card__icon {
  opacity: 0.2;
}

.stat-card--primary :deep(.el-statistic__number) {
  color: #409eff;
}

.stat-card--primary .stat-card__icon {
  color: #409eff;
}

.stat-card--success :deep(.el-statistic__number) {
  color: #67c23a;
}

.stat-card--success .stat-card__icon {
  color: #67c23a;
}

.stat-card--warning :deep(.el-statistic__number) {
  color: #e6a23c;
}

.stat-card--warning .stat-card__icon {
  color: #e6a23c;
}

.chart-row {
  margin-bottom: 20px;
}

.card-header {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.chart-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 160px;
  padding: 4px 0;
}

.bar-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.bar-item__label {
  width: 64px;
  font-size: 13px;
  color: #606266;
  text-align: right;
  flex-shrink: 0;
}

.bar-item__track {
  flex: 1;
  height: 22px;
  background-color: #f5f7fa;
  border-radius: 11px;
  overflow: hidden;
}

.bar-item__fill {
  height: 100%;
  border-radius: 11px;
  background: linear-gradient(90deg, #409eff, #79bbff);
  transition: width 0.6s ease;
  min-width: 4px;
}

.bar-item__fill--type {
  background: linear-gradient(90deg, #67c23a, #95d475);
}

.bar-item__count {
  width: 40px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  text-align: right;
  flex-shrink: 0;
}

.action-row {
  margin-bottom: 20px;
}

.action-card {
  cursor: pointer;
  border-radius: 8px;
  transition: transform 0.2s, box-shadow 0.2s;
}

.action-card:hover {
  transform: translateY(-2px);
}

.action-card__inner {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 4px 0;
}

.action-card__text h4 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.action-card__text p {
  font-size: 13px;
  color: #909399;
}
</style>
