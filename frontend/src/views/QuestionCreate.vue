<template>
  <div class="question-create">
    <div class="page-header">
      <h2>AI 出题</h2>
      <p class="subtitle">通过人工智能快速生成高质量题目</p>
    </div>

    <!-- 生成表单 -->
    <el-card shadow="never" class="form-card">
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
        label-position="right"
        class="generate-form"
      >
        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="学科" prop="subject_id">
              <el-select v-model="form.subject_id" placeholder="请选择学科" style="width: 100%">
                <el-option
                  v-for="(label, id) in subjectMap"
                  :key="id"
                  :label="label"
                  :value="Number(id)"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="年级" prop="grade_id">
              <el-select v-model="form.grade_id" placeholder="请选择年级" style="width: 100%">
                <el-option
                  v-for="(label, id) in gradeMap"
                  :key="id"
                  :label="label"
                  :value="Number(id)"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="题型" prop="question_type">
              <el-select v-model="form.question_type" placeholder="请选择题型" style="width: 100%">
                <el-option
                  v-for="(label, key) in typeMap"
                  :key="key"
                  :label="label"
                  :value="key"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="难度" prop="difficulty">
              <el-rate
                v-model="form.difficulty"
                :max="5"
                :texts="difficultyTexts"
                show-text
                :colors="['#67c23a', '#e6a23c', '#f56c6c']"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="生成数量" prop="count">
              <el-input-number
                v-model="form.count"
                :min="1"
                :max="20"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="知识点" prop="knowledge_points">
              <el-input
                v-model="knowledgeInput"
                placeholder="输入知识点后回车添加"
                @keyup.enter="addKnowledgePoint"
                style="width: 100%"
              >
                <template #append>
                  <el-button @click="addKnowledgePoint">添加</el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row v-if="form.knowledge_points.length" :gutter="24">
          <el-col :span="24">
            <el-form-item label="已选知识点">
              <div class="knowledge-tags">
                <el-tag
                  v-for="(point, idx) in form.knowledge_points"
                  :key="idx"
                  closable
                  type="primary"
                  effect="plain"
                  @close="removeKnowledgePoint(idx)"
                >
                  {{ point }}
                </el-tag>
              </div>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="generating"
            @click="handleGenerate"
          >
            <el-icon v-if="!generating"><MagicStick /></el-icon>
            {{ generating ? '正在生成...' : '生成题目' }}
          </el-button>
          <el-button size="large" @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 生成结果 -->
    <template v-if="generatedQuestions.length">
      <div class="result-header">
        <h3>生成结果</h3>
        <el-tag effect="plain" type="success">共 {{ generatedQuestions.length }} 题</el-tag>
      </div>

      <div class="question-list">
        <el-card
          v-for="(q, idx) in generatedQuestions"
          :key="idx"
          shadow="never"
          class="question-card"
        >
          <div class="question-card__header">
            <span class="question-card__index">第 {{ idx + 1 }} 题</span>
            <div class="question-card__tags">
              <el-tag :type="difficultyTagType(q.difficulty)" size="small" effect="dark">
                {{ difficultyMap[q.difficulty] || '-' }}
              </el-tag>
              <el-tag size="small" effect="plain">
                {{ typeMap[q.question_type] || q.question_type }}
              </el-tag>
            </div>
          </div>

          <div class="question-card__body">
            <p class="question-content">{{ q.content }}</p>

            <div v-if="parsedOptions(q).length" class="question-options">
              <div
                v-for="(opt, oi) in parsedOptions(q)"
                :key="oi"
                class="option-line"
                :class="{ 'option-line--answer': isCorrectOption(q, opt) }"
              >
                <span class="option-letter">{{ getOptionLabel(oi) }}.</span>
                <span>{{ typeof opt === 'object' ? (opt.text || opt.content || JSON.stringify(opt)) : opt }}</span>
                <el-icon v-if="isCorrectOption(q, opt)" class="option-check" color="#67c23a"><CircleCheck /></el-icon>
              </div>
            </div>

            <div class="question-meta">
              <div class="meta-item">
                <span class="meta-label">答案：</span>
                <span class="meta-value meta-value--answer">{{ q.answer }}</span>
              </div>
              <div v-if="q.explanation" class="meta-item">
                <span class="meta-label">解析：</span>
                <span class="meta-value">{{ q.explanation }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, CircleCheck } from '@element-plus/icons-vue'
import { generateQuestions } from '../api'

const formRef = ref(null)
const generating = ref(false)
const knowledgeInput = ref('')
const generatedQuestions = ref([])

const difficultyTexts = ['基础', '较易', '中等', '较难', '拓展']

const form = reactive({
  subject_id: undefined,
  grade_id: undefined,
  question_type: undefined,
  difficulty: 3,
  count: 5,
  knowledge_points: [],
})

const rules = {
  subject_id: [{ required: true, message: '请选择学科', trigger: 'change' }],
  grade_id: [{ required: true, message: '请选择年级', trigger: 'change' }],
  question_type: [{ required: true, message: '请选择题型', trigger: 'change' }],
  difficulty: [{ required: true, message: '请设置难度', trigger: 'change' }],
  count: [{ required: true, message: '请输入生成数量', trigger: 'change' }],
}

const subjectMap = {
  1: '数学',
  2: '语文',
  3: '英语',
  4: '科学',
}

const gradeMap = {
  1: '一年级',
  2: '二年级',
  3: '三年级',
  4: '四年级',
  5: '五年级',
  6: '六年级',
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

const difficultyMap = {
  1: '基础',
  2: '较易',
  3: '中等',
  4: '较难',
  5: '拓展',
}

function difficultyTagType(level) {
  const map = { 1: 'success', 2: 'info', 3: 'warning', 4: 'danger', 5: 'danger' }
  return map[level] || 'info'
}

function parsedOptions(question) {
  if (!question.options) return []
  try {
    const opts = typeof question.options === 'string' ? JSON.parse(question.options) : question.options
    return Array.isArray(opts) ? opts : []
  } catch {
    return []
  }
}

function getOptionLabel(idx) {
  return String.fromCharCode(65 + idx)
}

function isCorrectOption(question, opt) {
  if (!question.answer) return false
  const answer = String(question.answer).trim().toUpperCase()
  if (typeof opt === 'object') {
    const optVal = opt.label || opt.id || opt.key
    if (optVal && String(optVal).toUpperCase() === answer) return true
    if (opt.correct === true || opt.is_correct === true) return true
  }
  return false
}

function addKnowledgePoint() {
  const val = knowledgeInput.value.trim()
  if (val && !form.knowledge_points.includes(val)) {
    form.knowledge_points.push(val)
  }
  knowledgeInput.value = ''
}

function removeKnowledgePoint(idx) {
  form.knowledge_points.splice(idx, 1)
}

async function handleGenerate() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  generating.value = true
  generatedQuestions.value = []

  try {
    const payload = {
      subject_id: form.subject_id,
      grade_id: form.grade_id,
      question_type: form.question_type,
      difficulty: form.difficulty,
      count: form.count,
    }
    if (form.knowledge_points.length) {
      payload.knowledge_points = form.knowledge_points
    }

    const res = await generateQuestions(payload)
    if (res.data.success) {
      const items = res.data.data
      generatedQuestions.value = Array.isArray(items) ? items : []
      if (generatedQuestions.value.length === 0) {
        ElMessage.warning('生成成功，但未返回题目数据')
      } else {
        ElMessage.success(`成功生成 ${generatedQuestions.value.length} 道题目`)
      }
    } else {
      ElMessage.error(res.data.message || '生成失败')
    }
  } catch (e) {
    ElMessage.error('生成题目失败：' + (e.response?.data?.message || e.message))
  } finally {
    generating.value = false
  }
}

function handleReset() {
  formRef.value.resetFields()
  form.knowledge_points = []
  knowledgeInput.value = ''
  generatedQuestions.value = []
}
</script>

<style scoped>
.question-create {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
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

.form-card {
  margin-bottom: 24px;
  border-radius: 8px;
}

.generate-form {
  padding-top: 8px;
}

.knowledge-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.result-header h3 {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.question-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 40px;
}

.question-card {
  border-radius: 8px;
}

.question-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.question-card__index {
  font-size: 15px;
  font-weight: 600;
  color: #409eff;
}

.question-card__tags {
  display: flex;
  gap: 8px;
}

.question-card__body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.question-content {
  font-size: 15px;
  color: #303133;
  line-height: 1.8;
  white-space: pre-wrap;
}

.question-options {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.option-line {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 6px;
  font-size: 14px;
  color: #606266;
  background: #f5f7fa;
}

.option-line--answer {
  background: #f0f9eb;
  color: #67c23a;
  font-weight: 500;
}

.option-letter {
  font-weight: 600;
  flex-shrink: 0;
}

.option-check {
  margin-left: auto;
}

.question-meta {
  padding: 16px;
  background: #fafafa;
  border-radius: 6px;
  border: 1px solid #ebeef5;
}

.meta-item {
  margin-bottom: 8px;
  font-size: 14px;
  line-height: 1.6;
}

.meta-item:last-child {
  margin-bottom: 0;
}

.meta-label {
  font-weight: 600;
  color: #606266;
}

.meta-value {
  color: #303133;
  white-space: pre-wrap;
}

.meta-value--answer {
  color: #67c23a;
  font-weight: 600;
}
</style>
