<template>
  <div class="monitor-page">
    <el-row :gutter="24" class="monitor-row">
      <el-col :span="7" class="left-panel">
        <el-card class="config-card" shadow="hover">
          <template #header>
            <div class="panel-header">
              <el-icon size="18"><Link /></el-icon>
              <span>API配置列表</span>
              <el-badge :value="allConfigs.length" class="item" />
            </div>
          </template>
          <div class="config-list">
            <el-empty v-if="allConfigs.length === 0" description="暂无配置" :image-size="60" />
            <div
              v-else
              v-for="config in allConfigs"
              :key="config.id"
              class="config-item"
              :class="{ active: selectedConfig?.id === config.id }"
              @click="selectConfig(config)"
            >
              <div class="config-header">
                <div class="config-header-left">
                  <el-tag :type="getProviderTagType(config.provider)" size="small">
                    {{ getProviderName(config.provider) }}
                  </el-tag>
                  <el-tag v-if="config.source === 'local'" type="info" size="small" effect="plain">
                    本地
                  </el-tag>
                  <el-tag v-else type="primary" size="small" effect="plain">
                    数据库
                  </el-tag>
                </div>
                <span class="config-time">{{ formatTime(config.created_at || config.createdAt) }}</span>
              </div>
              <div class="config-url" :title="config.base_url || config.originalBaseUrl">
                <el-icon><Link /></el-icon>
                <span>{{ truncateUrl(config.base_url || config.originalBaseUrl) }}</span>
              </div>
              <div class="config-id" :title="config.id">
                ID: {{ config.id }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="17" class="right-panel">
        <el-card class="detail-card" shadow="hover">
          <template #header>
            <div class="detail-header">
              <template v-if="selectedConfig">
                <el-icon size="18" color="#409EFF"><InfoFilled /></el-icon>
                <span>{{ getProviderName(selectedConfig.provider) }} 配置详情</span>
              </template>
              <template v-else>
                <el-icon size="18"><Select /></el-icon>
                <span>请选择一个配置查看详情</span>
              </template>
            </div>
          </template>

          <div v-if="!selectedConfig" class="empty-detail">
            <el-empty description="请从左侧选择一个配置查看详情" :image-size="120" />
          </div>

          <div v-else class="detail-content">
            <el-tabs v-model="activeTab" class="detail-tabs">
              <el-tab-pane label="基本信息" name="basic">
                <div class="basic-info">
                  <el-descriptions :column="1" border size="small">
                    <el-descriptions-item label="配置ID">
                      <el-tag type="primary">{{ selectedConfig.id }}</el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="数据来源">
                      <el-tag :type="selectedConfig.source === 'local' ? 'info' : 'primary'">
                        {{ selectedConfig.source === 'local' ? '本地存储' : '数据库' }}
                      </el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="模型供应商">
                      <el-tag :type="getProviderTagType(selectedConfig.provider)">
                        {{ getProviderName(selectedConfig.provider) }}
                      </el-tag>
                    </el-descriptions-item>
                    <el-descriptions-item label="源API地址">
                      <div class="url-display">
                        <el-input :model-value="selectedConfig.base_url || selectedConfig.originalBaseUrl" readonly size="small" />
                        <el-button type="primary" link @click="copyToClipboard(selectedConfig.base_url || selectedConfig.originalBaseUrl)">
                          复制
                        </el-button>
                      </div>
                    </el-descriptions-item>
                    <el-descriptions-item label="中转密钥">
                      <div class="url-display">
                        <el-input 
                          :model-value="selectedConfig.proxy_key" 
                          type="password" 
                          show-password
                          readonly 
                          size="small" 
                        />
                        <el-button type="primary" link @click="copyToClipboard(selectedConfig.proxy_key)">
                          复制
                        </el-button>
                      </div>
                    </el-descriptions-item>
                    <el-descriptions-item label="中转地址">
                      <div class="url-display">
                        <el-input :model-value="getFullProxyUrl(selectedConfig)" readonly size="small" />
                        <el-button type="primary" link @click="copyToClipboard(getFullProxyUrl(selectedConfig))">
                          复制
                        </el-button>
                      </div>
                    </el-descriptions-item>
                    <el-descriptions-item label="创建时间">
                      <el-tag type="info">{{ formatDateTime(selectedConfig.created_at || selectedConfig.createdAt) }}</el-tag>
                    </el-descriptions-item>
                  </el-descriptions>
                </div>
              </el-tab-pane>

              <el-tab-pane label="链接历史" name="history">
                <div class="history-info">
                  <div v-if="loadingLogs" class="loading-history">
                    <el-icon class="is-loading" size="24"><Loading /></el-icon>
                    <span>加载历史记录中...</span>
                  </div>
                  <el-empty v-else-if="logs.length === 0" description="暂无请求记录" :image-size="80" />
                  <div v-else class="log-list">
                    <div
                      v-for="log in logs"
                      :key="log.id"
                      class="log-item"
                      @click="showLogDetail(log)"
                    >
                      <div class="log-header">
                        <div class="log-left">
                          <el-tag :type="log.status === '200' ? 'success' : 'danger'" size="small">
                            {{ log.method }}
                          </el-tag>
                          <span class="log-path">{{ truncatePath(log.path) }}</span>
                        </div>
                        <div class="log-right">
                          <el-tag :type="log.status === '200' ? 'success' : 'danger'" size="small">
                            {{ log.status }}
                          </el-tag>
                          <span class="log-time">{{ formatTime(log.created_at) }}</span>
                        </div>
                      </div>
                      <div v-if="log.messages && log.messages.length > 0" class="log-preview">
                        <div v-for="(msg, idx) in log.messages.slice(-2)" :key="idx" class="message-preview">
                          <el-tag :type="msg.role === 'user' ? 'primary' : 'success'" size="small">
                            {{ msg.role === 'user' ? '用户' : '助手' }}
                          </el-tag>
                          <span class="message-content">{{ truncateMessage(msg.content, 80) }}</span>
                        </div>
                        <div v-if="log.assistant_content" class="assistant-preview">
                          <el-tag type="success" size="small">助手回复</el-tag>
                          <span class="message-content">{{ truncateMessage(log.assistant_content, 100) }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </el-tab-pane>

              <el-tab-pane label="调用控制" name="control">
                <div class="control-info">
                  <div v-if="loadingStats" class="loading-stats">
                    <el-icon class="is-loading" size="24"><Loading /></el-icon>
                    <span>加载统计数据中...</span>
                  </div>
                  <template v-else-if="stats">
                    <el-row :gutter="20" class="stats-row">
                      <el-col :span="12">
                        <el-card class="stats-card" shadow="hover">
                          <div class="stats-icon blue">
                            <el-icon size="28"><DataLine /></el-icon>
                          </div>
                          <div class="stats-content">
                            <div class="stats-value">{{ stats.total_count }}</div>
                            <div class="stats-label">历史请求总数</div>
                          </div>
                        </el-card>
                      </el-col>
                      <el-col :span="12">
                        <el-card class="stats-card" shadow="hover">
                          <div class="stats-icon green">
                            <el-icon size="28"><TrendCharts /></el-icon>
                          </div>
                          <div class="stats-content">
                            <div class="stats-value">{{ stats.last_7d_count }}</div>
                            <div class="stats-label">近7天请求次数</div>
                          </div>
                        </el-card>
                      </el-col>
                    </el-row>

                    <el-card class="chart-card" shadow="hover">
                      <template #header>
                        <div class="chart-header">
                          <el-icon size="18"><LineChart /></el-icon>
                          <span>近7天请求趋势</span>
                        </div>
                      </template>
                      <div ref="chartRef" class="chart-container"></div>
                    </el-card>

                    <el-card class="limits-card" shadow="hover">
                      <template #header>
                        <div class="limits-header">
                          <el-icon size="18"><Lock /></el-icon>
                          <span>请求限制设置</span>
                        </div>
                      </template>
                      <el-form label-width="140px" class="limits-form">
                        <el-form-item label="禁用此链接">
                          <el-switch
                            v-model="limitForm.isDisabled"
                            active-text="已禁用"
                            inactive-text="正常使用"
                          />
                          <el-tag v-if="limitForm.isDisabled" type="danger" style="margin-left: 12px">
                            该链接已被禁用，用户无法使用
                          </el-tag>
                        </el-form-item>

                        <el-divider />

                        <el-form-item label="总请求上限">
                          <div class="limit-input-group">
                            <el-input-number
                              v-model="limitForm.maxTotalRequests"
                              :min="1"
                              :max="1000000"
                              placeholder="不限制"
                              style="width: 200px"
                            />
                            <span class="limit-hint">次</span>
                            <el-tag v-if="stats.max_total_requests && limitForm.maxTotalRequests" type="info" effect="plain">
                              已使用 {{ stats.current_total_count }} / {{ limitForm.maxTotalRequests }}
                            </el-tag>
                          </div>
                          <div class="form-hint">设置后，达到上限时链接将失效</div>
                        </el-form-item>

                        <el-form-item label="7天请求上限">
                          <div class="limit-input-group">
                            <el-input-number
                              v-model="limitForm.max7dRequests"
                              :min="1"
                              :max="100000"
                              placeholder="不限制"
                              style="width: 200px"
                            />
                            <span class="limit-hint">次/7天</span>
                            <el-tag v-if="stats.max_7d_requests && limitForm.max7dRequests" type="info" effect="plain">
                              近7天已使用 {{ stats.current_7d_count }} / {{ limitForm.max7dRequests }}
                            </el-tag>
                          </div>
                          <div class="form-hint">设置后，7天内达到上限时链接将失效</div>
                        </el-form-item>

                        <el-form-item>
                          <el-button
                            type="primary"
                            :loading="savingLimits"
                            @click="updateLimits"
                            style="width: 120px"
                          >
                            保存设置
                          </el-button>
                          <el-button
                            @click="() => {
                              limitForm.isDisabled = stats.is_disabled === 'true'
                              limitForm.maxTotalRequests = stats.max_total_requests ? parseInt(stats.max_total_requests) : null
                              limitForm.max7dRequests = stats.max_7d_requests ? parseInt(stats.max_7d_requests) : null
                            }"
                          >
                            重置
                          </el-button>
                        </el-form-item>
                      </el-form>
                    </el-card>
                  </template>
                  <el-empty v-else description="请先选择一个数据库存储的配置" :image-size="80" />
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog
      v-model="logDetailVisible"
      title="请求详情"
      width="800px"
      :close-on-click-modal="false"
    >
      <el-descriptions :column="1" border v-if="selectedLog">
        <el-descriptions-item label="请求ID">
          {{ selectedLog.id }}
        </el-descriptions-item>
        <el-descriptions-item label="请求方法">
          <el-tag>{{ selectedLog.method }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="请求路径">
          {{ selectedLog.path }}
        </el-descriptions-item>
        <el-descriptions-item label="响应状态">
          <el-tag :type="selectedLog.status === '200' ? 'success' : 'danger'">
            {{ selectedLog.status }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="请求时间">
          {{ formatDateTime(selectedLog.created_at) }}
        </el-descriptions-item>
      </el-descriptions>

      <el-divider content-position="left">对话内容</el-divider>
      
      <div v-if="selectedLog?.messages?.length > 0" class="dialog-messages">
        <div
          v-for="(msg, idx) in selectedLog.messages"
          :key="idx"
          class="dialog-message"
          :class="msg.role"
        >
          <div class="msg-role">
            <el-tag :type="msg.role === 'user' ? 'primary' : 'success'" size="small">
              {{ msg.role === 'user' ? '用户' : '助手' }}
            </el-tag>
          </div>
          <div class="msg-content">{{ msg.content }}</div>
        </div>
        <div v-if="selectedLog.assistant_content" class="dialog-message assistant">
          <div class="msg-role">
            <el-tag type="success" size="small">助手回复</el-tag>
          </div>
          <div class="msg-content">{{ selectedLog.assistant_content }}</div>
        </div>
      </div>
      <el-empty v-else description="无对话内容" :image-size="60" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { getAllConfigs, getConfigLogs, getConfigStats, updateConfigLimits } from '../api'
import * as echarts from 'echarts'

const dbConfigs = ref([])
const localConfigs = ref([])
const selectedConfig = ref(null)
const logs = ref([])
const loadingLogs = ref(false)
const activeTab = ref('basic')
const logDetailVisible = ref(false)
const selectedLog = ref(null)

const stats = ref(null)
const loadingStats = ref(false)
const chartRef = ref(null)
let chartInstance = null

const limitForm = ref({
  isDisabled: false,
  maxTotalRequests: null,
  max7dRequests: null
})

const savingLimits = ref(false)

const PROVIDER_NAMES = {
  openai: 'OpenAI',
  anthropic: 'Anthropic',
  zhipu: '智谱AI',
  deepseek: 'DeepSeek',
  qwen: '阿里千问',
  custom: '自定义'
}

const PROVIDER_TYPES = {
  openai: 'primary',
  anthropic: 'success',
  zhipu: 'warning',
  deepseek: 'danger',
  qwen: 'info',
  custom: ''
}

const allConfigs = computed(() => {
  const merged = []
  const seenIds = new Set()

  dbConfigs.value.forEach(config => {
    seenIds.add(config.id)
    merged.push({ ...config, source: 'database' })
  })

  localConfigs.value.forEach(config => {
    if (!seenIds.has(config.id)) {
      merged.push({ ...config, source: 'local' })
    }
  })

  return merged.sort((a, b) => {
    const timeA = new Date(a.created_at || a.createdAt || 0)
    const timeB = new Date(b.created_at || b.createdAt || 0)
    return timeB - timeA
  })
})

const getProviderName = (provider) => {
  return PROVIDER_NAMES[provider] || provider || '未知'
}

const getProviderTagType = (provider) => {
  return PROVIDER_TYPES[provider] || ''
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const formatDateTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

const truncateUrl = (url) => {
  if (!url) return ''
  if (url.length > 40) {
    return url.substring(0, 40) + '...'
  }
  return url
}

const truncatePath = (path) => {
  if (!path) return ''
  if (path.length > 30) {
    return '...' + path.substring(path.length - 30)
  }
  return path
}

const truncateMessage = (msg, maxLen = 80) => {
  if (!msg) return ''
  if (msg.length > maxLen) {
    return msg.substring(0, maxLen) + '...'
  }
  return msg
}

const getFullProxyUrl = (config) => {
  if (!config) return ''
  if (config.fullUrl) return config.fullUrl
  const baseUrl = window.location.origin
  return `${baseUrl}/proxy/${config.id}/v1`
}

const loadLocalConfigs = () => {
  const configs = JSON.parse(localStorage.getItem('apiConfigs') || '[]')
  localConfigs.value = configs
}

const loadDbConfigs = async () => {
  try {
    const response = await getAllConfigs()
    dbConfigs.value = response.data
  } catch (error) {
    console.error('加载配置列表失败:', error)
  }
}

const loadLogs = async (configId) => {
  if (!configId) return
  loadingLogs.value = true
  try {
    const response = await getConfigLogs(configId, 50)
    logs.value = response.data
  } catch (error) {
    console.error('加载日志失败:', error)
    logs.value = []
  } finally {
    loadingLogs.value = false
  }
}

const loadStats = async (configId) => {
  if (!configId) return
  loadingStats.value = true
  try {
    const response = await getConfigStats(configId)
    stats.value = response.data
    
    limitForm.value.isDisabled = stats.value.is_disabled === 'true'
    limitForm.value.maxTotalRequests = stats.value.max_total_requests ? parseInt(stats.value.max_total_requests) : null
    limitForm.value.max7dRequests = stats.value.max_7d_requests ? parseInt(stats.value.max_7d_requests) : null
    
    await nextTick()
    initChart()
  } catch (error) {
    console.error('加载统计数据失败:', error)
    stats.value = null
  } finally {
    loadingStats.value = false
  }
}

const initChart = () => {
  if (!chartRef.value || !stats.value) return
  
  if (!chartRef.value.offsetHeight || !chartRef.value.offsetWidth) {
    setTimeout(() => {
      initChart()
    }, 100)
    return
  }
  
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
  
  chartInstance = echarts.init(chartRef.value)
  
  const dates = stats.value.daily_stats.map(item => item.date)
  const counts = stats.value.daily_stats.map(item => item.count)
  
  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: '{b}<br/>请求次数: {c}'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      top: '10%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: {
        rotate: 45,
        interval: 0
      }
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      min: 0
    },
    series: [
      {
        name: '请求次数',
        type: 'line',
        smooth: true,
        data: counts,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        lineStyle: {
          color: '#409EFF',
          width: 2
        },
        itemStyle: {
          color: '#409EFF'
        }
      }
    ]
  }
  
  chartInstance.setOption(option)
  
  setTimeout(() => {
    chartInstance?.resize()
  }, 50)
}

const handleResize = () => {
  chartInstance?.resize()
}

const updateLimits = async () => {
  if (!selectedConfig.value) return
  
  const matchingDbConfig = dbConfigs.value.find(c => c.id === selectedConfig.value.id)
  if (!matchingDbConfig) {
    ElMessage.warning('只有数据库存储的配置才能设置限制')
    return
  }
  
  savingLimits.value = true
  try {
    await updateConfigLimits(selectedConfig.value.id, {
      is_disabled: limitForm.value.isDisabled,
      max_total_requests: limitForm.value.maxTotalRequests,
      max_7d_requests: limitForm.value.max7dRequests
    })
    
    ElMessage.success('设置已保存')
    await loadStats(selectedConfig.value.id)
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '保存失败')
  } finally {
    savingLimits.value = false
  }
}

const selectConfig = (config) => {
  selectedConfig.value = config
  activeTab.value = 'basic'
  stats.value = null
  
  const matchingDbConfig = dbConfigs.value.find(c => c.id === config.id)
  if (matchingDbConfig) {
    loadLogs(matchingDbConfig.id)
  } else {
    logs.value = []
  }
}

const showLogDetail = (log) => {
  selectedLog.value = log
  logDetailVisible.value = true
}

const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

watch(activeTab, (newTab) => {
  if (newTab === 'control' && selectedConfig.value) {
    const matchingDbConfig = dbConfigs.value.find(c => c.id === selectedConfig.value.id)
    if (matchingDbConfig) {
      loadStats(matchingDbConfig.id)
    }
  }
})

onMounted(() => {
  loadDbConfigs()
  loadLocalConfigs()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped>
.monitor-page {
  height: calc(100vh - 124px);
}

.monitor-row {
  height: 100%;
}

.left-panel {
  height: 100%;
}

.config-card {
  height: 100%;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
}

:deep(.el-card__body) {
  flex: 1;
  overflow: hidden;
  padding: 16px;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
}

.panel-header .item {
  margin-left: auto;
}

.config-list {
  height: 100%;
  overflow-y: auto;
}

.config-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid #EBEEF5;
  margin-bottom: 8px;
}

.config-item:hover {
  border-color: #409EFF;
  background: #ECF5FF;
}

.config-item.active {
  border-color: #409EFF;
  background: #ECF5FF;
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2);
}

.config-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.config-header-left {
  display: flex;
  align-items: center;
  gap: 6px;
}

.config-time {
  font-size: 12px;
  color: #909399;
}

.config-url {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #606266;
  margin-bottom: 4px;
}

.config-id {
  font-size: 12px;
  color: #909399;
  font-family: 'Consolas', monospace;
}

.right-panel {
  height: 100%;
}

.detail-card {
  height: 100%;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
}

.empty-detail {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.detail-content {
  height: 100%;
  overflow: hidden;
}

.detail-tabs {
  height: 100%;
}

:deep(.el-tabs__content) {
  height: calc(100% - 40px);
  overflow-y: auto;
}

.basic-info,
.history-info {
  padding: 10px 0;
}

.url-display {
  display: flex;
  align-items: center;
  gap: 8px;
}

.url-display .el-input {
  flex: 1;
}

.loading-history {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  gap: 12px;
  color: #909399;
}

.log-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.log-item {
  padding: 14px;
  border-radius: 8px;
  border: 1px solid #EBEEF5;
  cursor: pointer;
  transition: all 0.2s;
}

.log-item:hover {
  border-color: #C0C4CC;
  background: #FAFAFA;
}

.log-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.log-left,
.log-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.log-path {
  font-size: 13px;
  color: #606266;
  font-family: 'Consolas', monospace;
}

.log-time {
  font-size: 12px;
  color: #909399;
}

.log-preview {
  padding-top: 8px;
  border-top: 1px dashed #EBEEF5;
}

.message-preview {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 6px;
}

.assistant-preview {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed #E4E7ED;
}

.message-content {
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  flex: 1;
}

.dialog-messages {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dialog-message {
  padding: 12px;
  border-radius: 8px;
  background: #F5F7FA;
}

.dialog-message.user {
  background: #ECF5FF;
}

.dialog-message.assistant {
  background: #F0F9EB;
}

.msg-role {
  margin-bottom: 8px;
}

.msg-content {
  font-size: 14px;
  line-height: 1.7;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-word;
}

:deep(.el-descriptions__label) {
  font-weight: 600;
  background-color: #f5f7fa;
  width: 120px;
}

:deep(.el-descriptions__content) {
  padding-left: 16px;
}

.control-info {
  padding: 10px 0;
}

.loading-stats {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px;
  gap: 12px;
  color: #909399;
}

.stats-row {
  margin-bottom: 20px;
}

.stats-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-radius: 12px;
}

.stats-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stats-icon.blue {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.stats-icon.green {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

.stats-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stats-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}

.stats-label {
  font-size: 14px;
  color: #909399;
}

.chart-card {
  margin-bottom: 20px;
  border-radius: 12px;
}

.chart-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
}

.chart-container {
  height: 300px;
  width: 100%;
}

.limits-card {
  border-radius: 12px;
}

.limits-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
}

.limits-form {
  padding: 10px 0;
}

.limit-input-group {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.limit-hint {
  color: #909399;
  font-size: 14px;
}

.form-hint {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
</style>
