<template>
  <div class="paper-detail" v-loading="loading">
    <template v-if="paper">
      <!-- Paper Info Header -->
      <el-card shadow="never" class="info-card">
        <template #header>
          <div class="card-header">
            <span class="card-title">{{ paper.title || '未命名试卷' }}</span>
            <div class="header-actions">
              <el-button
                v-for="fmt in exportFormats"
                :key="fmt.value"
                size="small"
                @click="handleExport(fmt.value)"
              >
                <el-icon><Download /></el-icon>
                {{ fmt.label }}
              </el-button>
              <el-button size="small" @click="router.push('/papers')">
                返回列表
              </el-button>
            </div>
          </div>
        </template>

        <el-descriptions :column="4" border>
          <el-descriptions-item label="学科">
            {{ getSubjectLabel(paper.subject_id) }}
          </el-descriptions-item>
          <el-descriptions-item label="年级">
            {{ getGradeLabel(paper.grade_id) }}
          </el-descriptions-item>
          <el-descriptions-item label="试卷类型">
            {{ getPaperTypeLabel(paper.paper_type) }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusTagType(paper.status)" size="small">
              {{ getStatusLabel(paper.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="总分">
            {{ paper.total_score }} 分
          </el-descriptions-item>
          <el-descriptions-item label="考试时长">
            {{ paper.duration_min }} 分钟
          </el-descriptions-item>
          <el-descriptions-item label="试卷格式">
            {{ paper.format }}
          </el-descriptions-item>
          <el-descriptions-item label="题数">
            {{ paper.paper_questions?.length || 0 }} 题
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="paper.instructions" class="instructions">
          <h4>考试说明</h4>
          <p>{{ paper.instructions }}</p>
        </div>
      </el-card>

      <!-- Questions by Section -->
      <el-card
        v-for="section in sections"
        :key="section.name"
        shadow="never"
        class="section-card"
      >
        <template #header>
          <span class="section-title">{{ section.name }}</span>
          <span class="section-meta">
            共 {{ section.questions.length }} 题，共 {{ section.totalScore }} 分
          </span>
        </template>

        <div
          v-for="(item, idx) in section.questions"
          :key="item.id"
          class="question-item"
        >
          <div class="question-header">
            <span class="question-number">{{ idx + 1 }}.</span>
            <span class="question-content">{{ getQuestionContent(item.question) }}</span>
            <span class="question-score">（{{ item.score }} 分）</span>
          </div>

          <!-- Choice options -->
          <div
            v-if="isChoiceType(item.question) && getOptions(item.question).length"
            class="question-options"
          >
            <div
              v-for="(opt, oi) in getOptions(item.question)"
              :key="oi"
              class="option-item"
            >
              {{ opt }}
            </div>
          </div>
        </div>
      </el-card>

      <!-- Answer Key -->
      <el-card shadow="never" class="section-card">
        <template #header>
          <span class="section-title">参考答案</span>
        </template>

        <div
          v-for="(section, si) in sections"
          :key="'ans-' + section.name"
          class="answer-section"
        >
          <h4 class="answer-section-title">{{ section.name }}</h4>
          <div
            v-for="(item, idx) in section.questions"
            :key="'ans-' + item.id"
            class="answer-item"
          >
            <span class="answer-number">{{ idx + 1 }}.</span>
            <span class="answer-text">
              {{ item.question?.answer || '暂无答案' }}
            </span>
          </div>
        </div>
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { getPaper, exportPaper } from '../api'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const paper = ref(null)

const subjectOptions = [
  { value: 1, label: '数学' },
  { value: 2, label: '语文' },
  { value: 3, label: '英语' },
  { value: 4, label: '科学' },
]

const gradeOptions = Array.from({ length: 6 }, (_, i) => ({
  value: i + 1,
  label: `${i + 1} 年级`,
}))

const paperTypeOptions = [
  { value: 'unit_test', label: '单元测试' },
  { value: 'midterm', label: '期中考试' },
  { value: 'final', label: '期末考试' },
  { value: 'quiz', label: '小测验' },
  { value: 'practice', label: '练习卷' },
]

const exportFormats = [
  { value: 'docx', label: '导出 DOCX' },
  { value: 'pdf', label: '导出 PDF' },
  { value: 'markdown', label: '导出 Markdown' },
]

function getSubjectLabel(id) {
  return subjectOptions.find((o) => o.value === id)?.label ?? '-'
}

function getGradeLabel(id) {
  return gradeOptions.find((o) => o.value === id)?.label ?? '-'
}

function getPaperTypeLabel(val) {
  return paperTypeOptions.find((o) => o.value === val)?.label ?? '-'
}

function getStatusLabel(status) {
  const map = { draft: '草稿', final: '定稿', archived: '已归档' }
  return map[status] ?? status
}

function statusTagType(status) {
  const map = { draft: 'info', final: 'success', archived: 'warning' }
  return map[status] ?? 'info'
}

function getQuestionContent(question) {
  return question?.content || question?.question_text || '题目内容加载失败'
}

function isChoiceType(question) {
  const type = question?.question_type || question?.type || ''
  return type === 'choice' || type === 'multiple_choice'
}

function getOptions(question) {
  if (!question?.options) return []
  try {
    const parsed = typeof question.options === 'string'
      ? JSON.parse(question.options)
      : question.options
    if (Array.isArray(parsed)) return parsed
    return []
  } catch {
    return []
  }
}

const sections = computed(() => {
  if (!paper.value?.paper_questions) return []

  const grouped = {}
  for (const pq of paper.value.paper_questions) {
    const name = pq.section_name || '未分组'
    if (!grouped[name]) {
      grouped[name] = { name, questions: [], totalScore: 0 }
    }
    grouped[name].questions.push(pq)
    grouped[name].totalScore += pq.score || 0
  }

  // Sort questions within each section by sort_order
  for (const section of Object.values(grouped)) {
    section.questions.sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0))
  }

  return Object.values(grouped)
})

async function handleExport(format) {
  const paperId = route.params.id
  try {
    const res = await exportPaper(paperId, format)
    const blob = new Blob([res.data])
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    const ext = format === 'markdown' ? 'md' : format
    a.href = url
    a.download = `${paper.value.title || '试卷'}.${ext}`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '导出失败')
  }
}

async function fetchPaper() {
  const id = route.params.id
  if (!id) {
    ElMessage.error('试卷 ID 不存在')
    return
  }
  loading.value = true
  try {
    const res = await getPaper(id)
    paper.value = res.data.data
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '获取试卷详情失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchPaper()
})
</script>

<style scoped>
.paper-detail {
  height: 100%;
}
.info-card {
  margin-bottom: 16px;
}
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
}
.card-title {
  font-size: 18px;
  font-weight: 600;
}
.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.instructions {
  margin-top: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 6px;
}
.instructions h4 {
  margin-bottom: 8px;
  color: #303133;
  font-size: 14px;
}
.instructions p {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}
.section-card {
  margin-bottom: 16px;
}
.section-title {
  font-size: 16px;
  font-weight: 600;
}
.section-meta {
  margin-left: 12px;
  font-size: 13px;
  color: #909399;
}
.question-item {
  padding: 12px 0;
  border-bottom: 1px dashed #ebeef5;
}
.question-item:last-child {
  border-bottom: none;
}
.question-header {
  display: flex;
  align-items: flex-start;
  line-height: 1.7;
}
.question-number {
  flex-shrink: 0;
  font-weight: 600;
  color: #303133;
  margin-right: 6px;
}
.question-content {
  flex: 1;
  color: #303133;
  font-size: 14px;
  white-space: pre-wrap;
}
.question-score {
  flex-shrink: 0;
  color: #409eff;
  font-size: 13px;
  margin-left: 8px;
}
.question-options {
  margin: 8px 0 0 22px;
}
.option-item {
  padding: 3px 0;
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
}
.answer-section {
  margin-bottom: 16px;
}
.answer-section:last-child {
  margin-bottom: 0;
}
.answer-section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid #ebeef5;
}
.answer-item {
  padding: 4px 0;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}
.answer-number {
  font-weight: 600;
  color: #303133;
  margin-right: 4px;
}
.answer-text {
  white-space: pre-wrap;
}
</style>
