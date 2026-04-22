<template>
  <div class="test-page">
    <el-row :gutter="24">
      <el-col :span="8">
        <el-card class="config-panel" shadow="hover">
          <template #header>
            <div class="panel-header">
              <el-icon size="20"><Setting /></el-icon>
              <span>连接配置</span>
            </div>
          </template>

          <el-form
            ref="testConfigRef"
            :model="testConfig"
            :rules="testRules"
            label-position="top"
          >
            <el-form-item label="选择已有配置">
              <el-select
                v-model="selectedConfigId"
                placeholder="从历史配置中选择"
                style="width: 100%"
                @change="loadConfig"
                clearable
              >
                <el-option
                  v-for="config in savedConfigs"
                  :key="config.id"
                  :label="config.fullUrl"
                  :value="config.id"
                />
              </el-select>
            </el-form-item>

            <el-divider content-position="center">或手动输入</el-divider>

            <el-form-item label="中转地址" prop="baseUrl">
              <el-input
                v-model="testConfig.baseUrl"
                placeholder="例如：http://localhost:3000/proxy/xxxxx/v1"
                size="large"
              >
                <template #prefix>
                  <el-icon><Link /></el-icon>
                </template>
              </el-input>
            </el-form-item>

            <el-form-item label="中转密钥" prop="apiKey">
              <el-input
                v-model="testConfig.apiKey"
                type="password"
                placeholder="sk-xxxxxxxx"
                size="large"
                show-password
              >
                <template #prefix>
                  <el-icon><Key /></el-icon>
                </template>
              </el-input>
            </el-form-item>

            <el-form-item label="模型名称">
              <el-input
                v-model="testConfig.model"
                placeholder="例如：gpt-3.5-turbo, claude-3-sonnet"
                size="large"
              >
                <template #prefix>
                  <el-icon><Cpu /></el-icon>
                </template>
              </el-input>
              <div class="form-hint">
                模型名称取决于您配置的供应商
              </div>
            </el-form-item>

            <el-form-item label="流式输出">
              <el-switch
                v-model="testConfig.stream"
                active-text="开启"
                inactive-text="关闭"
              />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                :loading="testingConnection"
                @click="testConnection"
                style="width: 100%"
              >
                <el-icon v-if="!testingConnection"><Connection /></el-icon>
                测试连接
              </el-button>
            </el-form-item>
          </el-form>

          <el-divider content-position="center">快捷消息</el-divider>

          <div class="quick-messages">
            <el-button
              v-for="msg in quickMessages"
              :key="msg"
              size="small"
              @click="sendQuickMessage(msg)"
            >
              {{ msg }}
            </el-button>
          </div>

          <el-divider content-position="center">调用历史</el-divider>

          <div class="logs-container">
            <el-empty v-if="logs.length === 0" description="暂无调用记录" :image-size="60" />
            <div
              v-else
              class="log-list"
            >
              <div
                v-for="log in logs"
                :key="log.id"
                class="log-item"
                :class="{ success: log.status === '200', error: log.status !== '200' && log.status }"
              >
                <div class="log-method">{{ log.method }}</div>
                <div class="log-path">{{ log.path }}</div>
                <div class="log-status" :class="log.status === '200' ? 'success' : 'error'">
                  {{ log.status || '待定' }}
                </div>
                <div class="log-time">{{ formatTime(log.created_at) }}</div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card class="chat-panel" shadow="hover">
          <template #header>
            <div class="panel-header">
              <el-icon size="20"><ChatDotRound /></el-icon>
              <span>对话测试</span>
              <div class="header-actions">
                <el-button type="danger" text size="small" @click="clearChat">
                  <el-icon><Delete /></el-icon>
                  清空对话
                </el-button>
              </div>
            </div>
          </template>

          <div class="chat-container" ref="chatContainer">
            <div v-if="messages.length === 0" class="welcome-message">
              <el-empty description="开始对话前，请先配置并测试连接" :image-size="100">
                <template #description>
                  <div>
                    <p>1. 在左侧配置中转地址和密钥</p>
                    <p>2. 点击「测试连接」验证配置</p>
                    <p>3. 在下方输入消息开始对话</p>
                  </div>
                </template>
              </el-empty>
            </div>

            <div
              v-else
              class="message-list"
            >
              <div
                v-for="(msg, index) in messages"
                :key="index"
                class="message-item"
                :class="msg.role"
              >
                <div class="message-avatar">
                  <el-avatar
                    :size="40"
                    :class="msg.role === 'user' ? 'user-avatar' : 'assistant-avatar'"
                  >
                    <el-icon v-if="msg.role === 'user'"><User /></el-icon>
                    <el-icon v-else><Cpu /></el-icon>
                  </el-avatar>
                </div>
                <div class="message-content">
                  <div class="message-role">
                    {{ msg.role === 'user' ? '我' : '助手' }}
                  </div>
                  <template v-if="msg.role === 'assistant' && !msg.content && sending">
                    <div class="message-text typing-indicator">
                      <span class="dot"></span>
                      <span class="dot"></span>
                      <span class="dot"></span>
                    </div>
                  </template>
                  <div
                    v-else
                    class="message-text"
                    v-html="formatMessage(msg.content)"
                  >
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="chat-input-area">
            <el-input
              v-model="inputMessage"
              type="textarea"
              :rows="3"
              placeholder="输入消息，按 Ctrl+Enter 发送"
              :disabled="!connectionTested || sending"
              @keydown.ctrl.enter="sendMessage"
            />
            <div class="input-actions">
              <el-button
                type="primary"
                :loading="sending"
                :disabled="!inputMessage.trim() || !connectionTested"
                @click="sendMessage"
              >
                <el-icon v-if="!sending"><Promotion /></el-icon>
                发送
              </el-button>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, nextTick, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { getLogs } from '../api'

const route = useRoute()

const chatContainer = ref(null)
const savedConfigs = ref([])
const selectedConfigId = ref('')
const logs = ref([])
const messages = ref([])
const inputMessage = ref('')
const sending = ref(false)
const testingConnection = ref(false)
const connectionTested = ref(false)

const testConfig = reactive({
  baseUrl: '',
  apiKey: '',
  model: 'gpt-3.5-turbo',
  stream: true
})

const testRules = {
  baseUrl: [{ required: true, message: '请输入中转地址', trigger: 'blur' }],
  apiKey: [{ required: true, message: '请输入中转密钥', trigger: 'blur' }]
}

const quickMessages = [
  '你好',
  '介绍一下你自己',
  '用简单的语言解释人工智能',
  '帮我写一段Python代码'
]

const formatMessage = (content) => {
  if (!content) return ''
  try {
    return marked.parse(content)
  } catch {
    return content.replace(/\n/g, '<br>')
  }
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

const scrollToBottom = () => {
  nextTick(() => {
    if (chatContainer.value) {
      const messageList = chatContainer.value.querySelector('.message-list')
      if (messageList) {
        messageList.scrollTop = messageList.scrollHeight
      }
    }
  })
}

const loadSavedConfigs = () => {
  const configs = JSON.parse(localStorage.getItem('apiConfigs') || '[]')
  savedConfigs.value = configs
}

const loadConfig = (configId) => {
  const config = savedConfigs.value.find(c => c.id === configId)
  if (config) {
    testConfig.baseUrl = config.fullUrl
    testConfig.apiKey = config.proxy_key
  }
}

const testConnection = async () => {
  testingConnection.value = true
  try {
    const testMessages = [
      { role: 'user', content: 'Hi, please respond with "Connection successful" to confirm the connection is working.' }
    ]

    const response = await fetch(`${testConfig.baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${testConfig.apiKey}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: testConfig.model,
        messages: testMessages,
        stream: false,
        max_tokens: 100
      })
    })

    if (response.ok) {
      connectionTested.value = true
      ElMessage.success('连接测试成功！可以开始对话了')
      if (selectedConfigId.value) {
        loadLogs(selectedConfigId.value)
      }
    } else {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.detail || errorData.error?.message || `HTTP ${response.status}`)
    }
  } catch (error) {
    ElMessage.error(`连接测试失败: ${error.message}`)
    connectionTested.value = false
  } finally {
    testingConnection.value = false
  }
}

const loadLogs = async (configId) => {
  try {
    const response = await getLogs(configId, 20)
    logs.value = response.data
  } catch (error) {
    console.error('加载日志失败:', error)
  }
}

const sendMessage = async () => {
  if (!inputMessage.value.trim() || sending.value) return

  const userMessage = inputMessage.value.trim()
  inputMessage.value = ''

  messages.value.push({
    role: 'user',
    content: userMessage
  })

  scrollToBottom()

  sending.value = true

  const historyMessages = messages.value.slice(-10).map(m => ({
    role: m.role,
    content: m.content
  }))

  let assistantMessage = {
    role: 'assistant',
    content: ''
  }
  messages.value.push(assistantMessage)

  try {
    if (testConfig.stream) {
      const response = await fetch(`${testConfig.baseUrl}/chat/completions`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${testConfig.apiKey}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          model: testConfig.model,
          messages: historyMessages,
          stream: true,
          temperature: 0.7
        })
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || errorData.error?.message || `HTTP ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const text = decoder.decode(value)
        const lines = text.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data === '[DONE]') continue

            try {
              const json = JSON.parse(data)
              const delta = json.choices?.[0]?.delta?.content
              if (delta) {
                assistantMessage.content += delta
                scrollToBottom()
              }
            } catch (e) {
              // 忽略解析错误
            }
          }
        }
      }
    } else {
      const response = await fetch(`${testConfig.baseUrl}/chat/completions`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${testConfig.apiKey}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          model: testConfig.model,
          messages: historyMessages,
          stream: false,
          temperature: 0.7
        })
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || errorData.error?.message || `HTTP ${response.status}`)
      }

      const data = await response.json()
      assistantMessage.content = data.choices?.[0]?.message?.content || 'No response'
    }

    if (selectedConfigId.value) {
      loadLogs(selectedConfigId.value)
    }
  } catch (error) {
    assistantMessage.content = `❌ 错误: ${error.message}`
    ElMessage.error(`请求失败: ${error.message}`)
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

const sendQuickMessage = (msg) => {
  inputMessage.value = msg
}

const clearChat = () => {
  messages.value = []
}

onMounted(() => {
  loadSavedConfigs()
  
  if (route.query.configId) {
    selectedConfigId.value = route.query.configId
    loadConfig(route.query.configId)
  }
  if (route.query.url) {
    testConfig.baseUrl = route.query.url
  }
  if (route.query.key) {
    testConfig.apiKey = route.query.key
  }
})

watch(selectedConfigId, (newId) => {
  if (newId) {
    loadLogs(newId)
  }
})
</script>

<style scoped>
.test-page {
  height: calc(100vh - 124px);
}

.config-panel {
  height: 100%;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
}

.chat-panel {
  height: 100%;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
}

:deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  justify-content: space-between;
}

.panel-header > div:first-child {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.form-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.quick-messages {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.logs-container {
  overflow-y: auto;
  min-height: 150px;
  max-height: 450px;
  flex-shrink: 0;
}

.log-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.log-item {
  padding: 10px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 12px;
  border-left: 3px solid #dcdfe6;
}

.log-item.success {
  border-left-color: #67C23A;
}

.log-item.error {
  border-left-color: #F56C6C;
}

.log-method {
  font-weight: 600;
  color: #409EFF;
  margin-bottom: 4px;
}

.log-path {
  color: #606266;
  word-break: break-all;
  margin-bottom: 4px;
}

.log-status {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  background: #909399;
  color: white;
}

.log-status.success {
  background: #67C23A;
}

.log-status.error {
  background: #F56C6C;
}

.log-time {
  color: #909399;
  margin-top: 4px;
}

.chat-container {
  flex: 1;
  overflow-y: auto;
  padding-right: 10px;
}

.welcome-message {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.welcome-message p {
  margin: 8px 0;
  color: #909399;
}

.message-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 10px 0;
}

.message-item {
  display: flex;
  gap: 12px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.user-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.assistant-avatar {
  background: linear-gradient(135deg, #42b883 0%, #35495e 100%);
}

.message-content {
  max-width: 80%;
}

.message-role {
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
  padding-left: 4px;
}

.message-item.user .message-content {
  text-align: right;
}

.message-text {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  word-break: break-word;
}

.message-item.user .message-text {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-bottom-right-radius: 4px;
}

.message-item.assistant .message-text {
  background: #f5f7fa;
  color: #303133;
  border-bottom-left-radius: 4px;
}

.message-text :deep(p) {
  margin: 8px 0;
}

.message-text :deep(p:first-child) {
  margin-top: 0;
}

.message-text :deep(p:last-child) {
  margin-bottom: 0;
}

.message-text :deep(code) {
  background: rgba(0, 0, 0, 0.1);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Consolas', monospace;
  font-size: 0.9em;
}

.message-item.user .message-text :deep(code) {
  background: rgba(255, 255, 255, 0.2);
}

.message-text :deep(pre) {
  background: rgba(0, 0, 0, 0.05);
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 10px 0;
}

.message-item.user .message-text :deep(pre) {
  background: rgba(255, 255, 255, 0.1);
}

.message-text :deep(pre code) {
  background: none;
  padding: 0;
}

.typing-indicator {
  display: flex;
  gap: 6px;
  align-items: center;
}

.typing-indicator .dot {
  width: 8px;
  height: 8px;
  background: #909399;
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-indicator .dot:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator .dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.4;
  }
  30% {
    transform: translateY(-6px);
    opacity: 1;
  }
}

.chat-input-area {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #EBEEF5;
}

.input-actions {
  margin-top: 12px;
  text-align: right;
}
</style>
