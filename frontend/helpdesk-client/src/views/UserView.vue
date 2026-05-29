<template>
  <div class="bg-slate-50 h-screen flex flex-col overflow-hidden text-slate-800">
    <div class="flex flex-1 h-full w-full overflow-hidden">
      
      <div class="w-80 bg-white border-r border-slate-200 flex flex-col h-full shrink-0">
        <div class="p-4 border-b border-slate-200 bg-slate-900 text-white flex flex-col gap-2">
          <div class="flex justify-between items-center">
            <h1 class="font-bold text-lg tracking-tight">Мои Обращения</h1>
            <span class="px-2 py-0.5 bg-indigo-500 text-[10px] uppercase font-extrabold rounded-md">Guest</span>
          </div>
          </div>

        <div class="p-4 border-b border-slate-100">
          <button @click="createNewTicket" class="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2.5 px-4 rounded-xl shadow-sm transition-all flex items-center justify-center gap-2 text-sm">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" class="w-4 h-4"><path stroke-linecap="round" stroke-linejoin="round" d="M12 4.5v15m7.5-7.5h-15" /></svg>
            Создать новый тикет
          </button>
        </div>

        <div class="flex-1 overflow-y-auto p-2 space-y-1">
          <div v-if="tickets.length === 0" class="text-center text-xs text-slate-400 py-8">
            Нет активных обращений
          </div>
          <div 
            v-for="ticket in tickets" 
            :key="ticket.id"
            @click="selectTicket(ticket.id, ticket.status)"
            :class="[
              'p-3 rounded-xl cursor-pointer transition-all border mb-1',
              activeTicketId === ticket.id ? 'bg-indigo-50 border-indigo-200 shadow-sm' : 'bg-white border-slate-100 hover:border-slate-300'
            ]"
          >
            <div class="flex justify-between items-start gap-2 mb-1">
              <span class="text-xs font-mono font-bold text-slate-700 truncate block max-w-[140px]">#{{ ticket.id.substring(0, 8) }}</span>
            </div>
            <p class="text-xs text-slate-500 truncate">{{ ticket.summary || 'Без описания...' }}</p>
            <span class="text-[10px] text-slate-400 block text-right mt-1">
              {{ new Date(ticket.updated_at).toLocaleTimeString() }}
            </span>
          </div>
        </div>
      </div>

      <div class="flex-1 flex flex-col h-full bg-slate-50 relative min-w-0">
        
        <div class="h-16 bg-white border-b border-slate-200 px-6 flex justify-between items-center shadow-sm z-10 shrink-0">
          <div>
            <h3 class="font-bold text-slate-800 text-sm md:text-base">
              {{ activeTicketId ? `Обращение #${activeTicketId.substring(0, 18)}...` : 'Выберите тикет из списка слева' }}
            </h3>
            </div>
          <div class="flex items-center gap-3">
            <button 
              v-if="activeTicketId && !isTicketClosed" 
              @click="closeCurrentTicket" 
              class="bg-rose-50 hover:bg-rose-100 text-rose-600 border border-rose-200 text-xs font-semibold py-1.5 px-3 rounded-lg transition-all"
            >
              Закрыть тикет
            </button>
          </div>
        </div>

        <div ref="chatContainer" class="flex-1 overflow-y-auto p-6 space-y-4 bg-slate-50 flex flex-col">
          
          <div v-if="!activeTicketId" class="m-auto text-center max-w-sm text-slate-400 space-y-2">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1" stroke="currentColor" class="w-12 h-12 mx-auto opacity-40"><path stroke-linecap="round" stroke-linejoin="round" d="M20.25 8.511c.083.287.083.593 0 .88l-1.54 5.346a2.25 2.25 0 0 1-2.164 1.627H7.453a2.25 2.25 0 0 1-2.164-1.627l-1.54-5.346a2.25 2.25 0 0 1 0-.88l1.54-5.346a2.25 2.25 0 0 1 2.164-1.627h9.094a2.25 2.25 0 0 1 2.164 1.627l1.54 5.346ZM21.75 19.5v.75a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25v-.75m0-3 1.518-4.518a4.5 4.5 0 0 1 5.414-3.086L12 7.5l5.318-1.773a4.5 4.5 0 0 1 5.414 3.086L24 16.5" /></svg>
            <p class="text-sm">Добро пожаловать в службу поддержки. Выберите диалог или создайте новый, чтобы начать общение с ИИ-ассистентом.</p>
          </div>
          
          <div v-else-if="isLoadingHistory" class="m-auto text-xs text-slate-400">
            Загрузка истории...
          </div>
          
          <div v-else-if="messages.length === 0" class="m-auto text-xs text-slate-400">
            Диалог пуст. Начните общение первым.
          </div>

          <template v-else>
            <div v-for="msg in messages" :key="msg.id" :class="getMessageWrapClass(msg.sender_type)">
              
              <span v-if="msg.sender_type.toLowerCase() === 'system'" class="bg-slate-200/70 text-slate-600 text-[11px] px-3 py-1 rounded-md font-medium">
                {{ msg.text }}
              </span>
              
              <div v-else class="max-w-[75%] flex flex-col">
                <div :class="['p-3.5 rounded-2xl text-sm shadow-sm leading-relaxed', getBubbleClass(msg.sender_type)]">
                  
                  <span v-if="msg.sender_type.toLowerCase() === 'ai'" class="text-[9px] font-bold block mb-0.5 uppercase tracking-wider text-purple-500">
                    {{ msg.isTyping ? 'AI печатает...' : 'AI помощник' }}
                  </span>
                  <span v-else-if="getRoleBadge(msg.sender_type)" class="text-[9px] font-bold block mb-0.5 uppercase tracking-wider" :class="getRoleBadge(msg.sender_type).color">
                    {{ getRoleBadge(msg.sender_type).text }}
                  </span>
                  
                  <div v-if="msg.sender_type.toLowerCase() === 'ai'" class="markdown-body" v-html="renderMarkdown(msg.text)"></div>
                  <div v-else class="whitespace-pre-wrap">{{ msg.text }}</div>
                </div>
              </div>

            </div>
          </template>
        </div>

        <div v-if="actionType" class="mx-6 mb-2 p-4 bg-amber-50 border border-amber-200 rounded-xl flex flex-col md:flex-row md:items-center md:justify-between gap-4 shadow-sm animate-fade-in shrink-0">
          
          <template v-if="actionType === 'RESOLUTION_REQUEST'">
            <div>
              <h4 class="text-sm font-bold text-amber-900">ИИ считает, что проблема решена</h4>
              <p class="text-xs text-amber-700">Пожалуйста, подтвердите закрытие тикета или продолжите диалог.</p>
            </div>
            <div class="flex gap-2 shrink-0">
              <button @click="submitResolution(false)" class="bg-white hover:bg-slate-100 border border-amber-300 text-amber-900 font-semibold text-xs py-2 px-4 rounded-xl transition-all">Проблема не решена</button>
              <button @click="submitResolution(true)" class="bg-green-600 hover:bg-green-700 text-white font-semibold text-xs py-2 px-4 rounded-xl shadow-sm transition-all">Да, закрыть обращение</button>
            </div>
          </template>
          
          <template v-if="actionType === 'RATING_REQUEST'">
            <div>
              <h4 class="text-sm font-bold text-amber-900">Оцените качество обслуживания</h4>
              <p class="text-xs text-amber-700">Помогите нам стать лучше. Поставьте оценку от 1 до 5 звезд.</p>
            </div>
            <div class="flex items-center gap-1.5 shrink-0 bg-white p-1.5 rounded-xl border border-amber-200">
              <button v-for="star in 5" :key="star" @click="submitRating(star)" class="w-8 h-8 rounded-lg text-sm font-bold bg-amber-100 text-amber-700 hover:bg-amber-500 hover:text-white transition-all">
                {{ star }}
              </button>
            </div>
          </template>

        </div>

        <div class="p-4 bg-white border-t border-slate-200 shrink-0">
          <form @submit.prevent="sendMessage" class="flex gap-2 max-w-5xl mx-auto items-end">
            <textarea 
              v-model="inputMessage"
              @keydown.enter.prevent="sendMessage"
              :disabled="isTicketClosed || !activeTicketId"
              rows="1" 
              class="flex-1 p-3 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500 bg-slate-50 disabled:opacity-50 text-sm resize-none" 
              :placeholder="isTicketClosed ? 'Обращение закрыто' : (activeTicketId ? 'Напишите ваше сообщение (Enter для отправки)...' : 'Выберите тикет для начала ввода...')"
            ></textarea>
            <button 
              type="submit" 
              :disabled="!inputMessage.trim() || isTicketClosed || !activeTicketId"
              class="bg-indigo-600 hover:bg-indigo-700 text-white p-3 rounded-xl shadow transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" class="w-5 h-5"><path stroke-linecap="round" stroke-linejoin="round" d="M6 12 3.269 3.125A59.769 59.769 0 0 1 21.485 12 59.768 59.768 0 0 1 3.27 20.875L5.999 12Zm0 0h7.5" /></svg>
            </button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { io } from 'socket.io-client'
import { marked } from 'marked' // Для рендера Markdown

const API_BASE = "http://localhost:8000"
const token = ref(localStorage.getItem("access_token") || "")
let socket = null

const tickets = ref([])
const activeTicketId = ref(null)
const activeTicketStatus = ref("")
const messages = ref([])
// P.S: streamChunks удалён! Теперь всё хранится в едином массиве messages для решения багов с прыгающими анимациями.
const inputMessage = ref('')
const actionType = ref(null)
const isLoadingHistory = ref(false)
const chatContainer = ref(null)

// -- Вычисляемые свойства --
const isTicketClosed = computed(() => {
  return ['closed', 'resolved'].includes(activeTicketStatus.value?.toLowerCase())
})

const getHeaders = () => ({
  "Content-Type": "application/json",
  "Authorization": `Bearer ${token.value}`
})

// -- Парсер Markdown --
const renderMarkdown = (text) => {
  if (!text) return '';
  return marked.parse(text);
}

// -- Авторизация и Загрузка --
const performGuestAuth = async () => {
  try {
    const response = await fetch(`${API_BASE}/api/v1/auth/guest/login`, { method: "POST" })
    if (!response.ok) throw new Error("Auth failed")
    const data = await response.json()
    token.value = data.access_token
    localStorage.setItem("access_token", token.value)
  } catch (e) {
    console.error(e)
    alert("Критическая ошибка авторизации. Перепроверьте бэкенд.")
  }
}

const loadTicketsList = async () => {
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets`, { headers: getHeaders() })
    if (response.status === 401) {
      await performGuestAuth()
      return loadTicketsList()
    }
    tickets.value = await response.json()
  } catch (e) {
    console.error("Ошибка загрузки списка тикетов:", e)
  }
}

// -- Действия с тикетами --
const createNewTicket = async () => {
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets`, {
      method: "POST",
      headers: getHeaders()
    })
    if (!response.ok) throw new Error("Не удалось создать тикет")
    const ticketId = await response.json()
    await loadTicketsList()
    await selectTicket(ticketId, 'ai_active')
  } catch (e) {
    alert("Ошибка при создании тикета: " + e.message)
  }
}

const closeCurrentTicket = async () => {
  if (!activeTicketId.value || !confirm("Вы действительно хотите принудительно закрыть это обращение?")) return
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/close`, {
      method: "POST",
      headers: getHeaders()
    })
    if (response.ok) {
      actionType.value = null
      await loadTicketsList()
      await selectTicket(activeTicketId.value, 'closed')
    }
  } catch (e) {
    console.error(e)
  }
}

const selectTicket = async (ticketId, status) => {
  activeTicketId.value = ticketId
  activeTicketStatus.value = status
  actionType.value = null
  messages.value = []
  isLoadingHistory.value = true

  if (socket && socket.connected) {
    socket.emit('join_ticket', { ticket_id: ticketId })
  }

  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${ticketId}/history`, { headers: getHeaders() })
    if (!response.ok) throw new Error()
    
    // ПУНКТ 4: Добавлена сортировка по дате или ID, чтобы старые сообщения точно были сверху, а новые падали вниз.
    const history = await response.json()
    messages.value = history.sort((a, b) => new Date(a.created_at || 0) - new Date(b.created_at || 0))
    
    await scrollToBottom()
  } catch (e) {
    console.error("Не удалось загрузить историю диалога", e)
  } finally {
    isLoadingHistory.value = false
    await loadTicketsList()
  }
}

// -- Отправка и Socket.io --
const sendMessage = () => {
  const text = inputMessage.value.trim()
  if (!text || !activeTicketId.value || isTicketClosed.value) return

  socket.emit('send_message', {
    ticket_id: activeTicketId.value,
    text: text
  })

  inputMessage.value = ''
}

const setupSocket = () => {
  socket = io(`${API_BASE}/`, {
    auth: { token: token.value },
    transports: ['websocket']
  })

  socket.on('connect', () => {
    if (activeTicketId.value) {
      socket.emit('join_ticket', { ticket_id: activeTicketId.value })
    }
  })

  socket.on('chat_message', async (payload) => {
    // Ищем, не прилетал ли этот текст кусками ранее
    let existingMsg = messages.value.find(m => m.id === payload.message_id)
    
    if (existingMsg) {
      existingMsg.text = payload.text || existingMsg.text
      existingMsg.isTyping = false
    } else {
      messages.value.push({ ...payload, isTyping: false })
    }
    await scrollToBottom()
  })

  // ПУНКТЫ 3, 4 и 5: Переписан стриминг текста прямо в массив сообщений
  socket.on('stream_chunk', async (payload) => {
    if (payload.ticket_id !== activeTicketId.value) return
    
    let aiMessage = messages.value.find(m => m.id === payload.message_id)
    
    // Создаем сообщение, если его еще нет
    if (!aiMessage) {
      aiMessage = {
        id: payload.message_id,
        text: payload.chunk || '',
        sender_type: 'ai',
        isTyping: !payload.is_final
      }
      messages.value.push(aiMessage)
    } else {
      // Дописываем текст
      aiMessage.text += (payload.chunk || '')
      
      // Если пришел финальный кусок — меняем статус (отключит надпись "AI печатает...")
      if (payload.is_final) {
        aiMessage.isTyping = false
      }
    }
    
    await scrollToBottom()
  })

  socket.on('ui_action', async (payload) => {
    if (payload.ticket_id !== activeTicketId.value) return
    actionType.value = payload.action_type
    await scrollToBottom()
  })

  socket.on('ticket_update', (payload) => {
    if (payload.ticket_id === activeTicketId.value && payload.status) {
      activeTicketStatus.value = payload.status
    }
    loadTicketsList()
  })

  socket.on('server_error', (payload) => {
    console.error("Socket Error:", payload.message)
    messages.value.push({ sender_type: 'system', text: `Ошибка сервера: ${payload.message}` })
  })
}

// -- Обработчики Actions --
const submitResolution = (isResolved) => {
  if (!activeTicketId.value) return
  socket.emit('answer_resolution', {
    ticket_id: activeTicketId.value,
    is_resolved: isResolved
  })
  actionType.value = null
}

const submitRating = (rating) => {
  if (!activeTicketId.value) return
  socket.emit('answer_rating', {
    ticket_id: activeTicketId.value,
    rating: rating
  })
  actionType.value = null
  // ПУНКТ 7: alert удален
}

// -- Вспомогательные функции UI --
const scrollToBottom = async () => {
  await nextTick() 
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

const getMessageWrapClass = (senderType) => {
  const role = senderType.toLowerCase()
  if (role === 'system') return "flex justify-center my-2"
  const isUser = ['user', 'customer', 'client'].includes(role)
  // ПУНКТ 3: Убрана анимация animate-fade-in из обертки, чтобы не перезапускалась.
  return `flex ${isUser ? 'justify-end' : 'justify-start'} w-full`
}

const getBubbleClass = (senderType) => {
  const role = senderType.toLowerCase()
  if (['user', 'customer', 'client'].includes(role)) {
    return 'bg-indigo-600 text-white rounded-br-none'
  } else if (role === 'ai') {
    return 'bg-purple-100 text-purple-900 border-purple-200 border rounded-bl-none'
  } else if (role === 'operator') {
    return 'bg-emerald-100 text-slate-900 border-emerald-200 border rounded-bl-none'
  }
  return 'bg-slate-100 text-slate-800 border rounded-bl-none'
}

const getRoleBadge = (senderType) => {
  const role = senderType.toLowerCase()
  if (role === 'ai') return { text: 'AI Помощник', color: 'text-purple-500' }
  if (role === 'operator') return { text: 'Оператор', color: 'text-emerald-600' }
  if (!['user', 'customer', 'client', 'system'].includes(role)) return { text: role, color: 'text-slate-500' }
  return null
}

// -- Инициализация --
onMounted(async () => {
  if (!token.value) {
    await performGuestAuth()
  }
  setupSocket()
  await loadTicketsList()
})
</script>

<style>
/* Стили для того, чтобы Markdown рендерился корректно, даже без Tailwind Typography */
.markdown-body p { margin-bottom: 0.5em; }
.markdown-body strong { font-weight: 700; }
.markdown-body ul { list-style-type: disc; margin-left: 1.5em; margin-bottom: 0.5em; }
.markdown-body ol { list-style-type: decimal; margin-left: 1.5em; margin-bottom: 0.5em; }
.markdown-body li { margin-bottom: 0.25em; }
.markdown-body p:last-child, .markdown-body ul:last-child { margin-bottom: 0; }
</style>