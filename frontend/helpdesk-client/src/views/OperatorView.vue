<template>
  <div class="bg-slate-100 h-screen flex flex-col overflow-hidden font-sans text-slate-800">
    <div v-if="!isAuthenticated" class="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center">
      <div class="bg-white p-8 rounded-2xl shadow-xl w-full max-w-md border border-slate-100">
        <div class="text-center mb-6">
          <h2 class="text-2xl font-bold text-slate-900">Вход для операторов</h2>
          <p class="text-sm text-slate-500 mt-1">Введите ваши учетные данные Helpdesk AI</p>
        </div>
        <form @submit.prevent="handleLogin" class="space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-600 uppercase tracking-wider mb-1">Email:</label>
            <input v-model="loginForm.email" type="email" required class="w-full p-3 border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm" placeholder="operator@company.com">
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-600 uppercase tracking-wider mb-1">Пароль:</label>
            <input v-model="loginForm.password" type="password" required class="w-full p-3 border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm" placeholder="••••••••">
          </div>
          <button type="submit" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 rounded-xl shadow-sm transition-all text-sm">
            Войти в систему
          </button>
        </form>
      </div>
    </div>

    <div v-else class="flex flex-1 h-full w-full overflow-hidden">
      <div class="w-80 bg-slate-900 text-slate-300 flex flex-col h-full shrink-0">
        <div class="p-4 bg-slate-950 border-b border-slate-800 flex justify-between items-center">
          <div>
            <h1 class="font-bold text-white text-sm tracking-wide uppercase">Панель Оператора</h1>
          </div>
          <button @click="handleLogout" class="text-xs text-slate-400 hover:text-rose-400 underline transition-all">Выйти</button>
        </div>

        <div class="p-2 grid grid-cols-2 gap-1 bg-slate-950/40 border-b border-slate-800 text-xs font-medium">
          <button @click="currentTab = 'pending'" :class="['py-2 px-3 rounded-lg text-center transition-all', currentTab === 'pending' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white']">
            В очереди (<span>{{ pendingTickets.length }}</span>)
          </button>
          <button @click="currentTab = 'my'" :class="['py-2 px-3 rounded-lg text-center transition-all', currentTab === 'my' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white']">
            Мои тикеты (<span>{{ myTickets.length }}</span>)
          </button>
        </div>

        <div class="flex-1 overflow-y-auto p-2 space-y-1">
          <div v-if="displayedTickets.length === 0" class="text-center text-xs text-slate-500 py-8 font-light">
            Вкладка пуста
          </div>
          
          <div 
            v-for="ticket in displayedTickets" 
            :key="ticket.id"
            @click="selectTicket(ticket.id)"
            :class="[
              'p-3 rounded-xl cursor-pointer transition-all border-l-4 mb-1 text-xs border-y border-r',
              ticket.id === activeTicketId ? 'bg-slate-800 text-white font-medium border-slate-700' : 'bg-slate-900/60 hover:bg-slate-800/50 border-slate-900 text-slate-400',
              ticket.priority >= 4 ? 'border-l-rose-500 bg-rose-950/20' : (ticket.priority <= 2 ? 'border-l-slate-500' : 'border-l-amber-500')
            ]"
          >
            <div class="flex justify-between items-center mb-1">
              <span class="font-mono font-bold text-slate-200">#{{ ticket.id.substring(0,8) }}</span>
              <span class="text-[9px] bg-slate-800 px-1.5 py-0.5 rounded border border-slate-700 text-slate-300">⭐ {{ ticket.priority || 1 }}</span>
            </div>
            <p class="truncate text-slate-300">{{ ticket.summary || 'Без темы...' }}</p>
            <div class="text-[9px] mt-1 text-slate-500 text-right">{{ formatTime(ticket.updated_at) }}</div>
          </div>
        </div>
      </div>

      <div class="flex-1 flex flex-col h-full bg-slate-50 relative">
        
        <div v-if="activeTicket" class="h-20 bg-white border-b border-slate-200 px-6 flex justify-between items-center shadow-sm shrink-0">
          <div class="truncate max-w-md">
            <div class="flex items-center gap-2">
              <h3 class="font-bold text-slate-900 text-sm font-mono">#{{ activeTicket.id }}</h3>
              <span :class="[
                'px-2 py-0.5 text-[10px] uppercase font-bold rounded border',
                activeTicket.status === 'operator_active' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-amber-50 text-amber-700 border-amber-200'
              ]">{{ activeTicket.status }}</span>
            </div>
            <p class="text-xs text-slate-500 truncate mt-0.5">{{ activeTicket.summary || 'Описание отсутствует' }}</p>
          </div>
          
          <div class="flex items-center gap-2">
            <button v-if="activeTicket.status === 'pending_operator'" @click="claimTicket" class="bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold py-2 px-4 rounded-xl shadow-sm">
              Взять в работу
            </button>
            
            <div v-else class="flex items-center gap-2">
              <select :value="activeTicket.priority || 1" @change="changePriority($event.target.value)" class="bg-slate-50 border border-slate-200 p-2 rounded-xl text-xs font-medium focus:outline-none">
                <option value="1">⭐ 1 (Низкий)</option>
                <option value="2">⭐ 2</option>
                <option value="3">⭐ 3 (Средний)</option>
                <option value="4">⭐ 4</option>
                <option value="5">⭐ 5 (Критичный)</option>
              </select>
              
              <button @click="promptTransfer" class="bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 text-xs font-medium py-2 px-3 rounded-xl">
                Перевести
              </button>
              <button @click="closeTicket" class="bg-rose-50 hover:bg-rose-100 text-rose-600 border border-rose-200 text-xs font-semibold py-2 px-3 rounded-xl">
                Закрыть тикет
              </button>
            </div>
          </div>
        </div>

        <div class="flex-1 flex overflow-hidden w-full">
          <div class="flex-1 flex flex-col h-full justify-between">
            <div ref="chatContainer" class="flex-1 overflow-y-auto p-6 space-y-4">
              
              <div v-if="!activeTicket" class="m-auto text-center text-slate-400 max-w-xs py-24">
                <p class="text-sm">Выберите обращение из очереди для просмотра контекста и начала диалога.</p>
              </div>

              <div v-else-if="isLoadingHistory" class="m-auto text-xs text-slate-400 text-center py-10">
                Подгрузка истории обращений...
              </div>

              <div v-else-if="chatMessages.length === 0" class="m-auto text-xs text-slate-400 text-center py-10">
                История пуста.
              </div>

              <template v-else>
                <div 
                  v-for="(msg, index) in chatMessages" 
                  :key="index"
                  :class="[
                    'w-full animate-fade-in mb-2',
                    msg.sender_type.toLowerCase() === 'system' ? 'flex justify-center my-1 text-[10px] text-slate-400 font-mono' : 'flex',
                    msg.sender_type.toLowerCase() === 'operator' ? 'justify-end' : (msg.sender_type.toLowerCase() !== 'system' ? 'justify-start' : '')
                  ]"
                >
                  <span v-if="msg.sender_type.toLowerCase() === 'system'">[SYSTEM] {{ msg.text }}</span>
                  
                  <div v-else-if="msg.isStream" class="max-w-[80%] flex flex-col">
                    <div class="p-3 rounded-2xl text-xs shadow-sm leading-relaxed bg-purple-50 text-purple-900 border border-purple-100 rounded-bl-none">
                      <span class="text-[9px] text-purple-500 font-bold block mb-0.5 animate-pulse">AI ОТВЕЧАЕТ...</span>
                      <div class="whitespace-pre-wrap">{{ msg.text }}</div>
                    </div>
                  </div>

                  <div v-else class="max-w-[80%] flex flex-col">
                    <div :class="[
                      'p-3 rounded-2xl text-xs shadow-sm leading-relaxed',
                      msg.sender_type.toLowerCase() === 'operator' ? 'bg-blue-600 text-white rounded-br-none' : 'bg-white text-slate-800 border border-slate-200 rounded-bl-none'
                    ]">
                      <span v-if="msg.sender_type.toLowerCase() === 'user'" class="text-[9px] text-indigo-600 font-extrabold uppercase block mb-0.5">Клиент</span>
                      <span v-if="msg.sender_type.toLowerCase() === 'ai'" class="text-[9px] text-purple-600 font-extrabold uppercase block mb-0.5">AI Помощник</span>
                      <span v-if="msg.sender_type.toLowerCase() === 'operator'" class="text-[9px] text-blue-200 font-extrabold uppercase block mb-0.5">Вы (Оператор)</span>
                      
                      <div class="whitespace-pre-wrap">{{ msg.text }}</div>
                    </div>
                  </div>
                </div>
              </template>
            </div>

            <div class="p-4 bg-white border-t border-slate-200 shrink-0">
              <form @submit.prevent="handleSendMessage" class="flex gap-2 max-w-4xl mx-auto items-end">
                <textarea 
                  v-model="inputMessage"
                  :disabled="!isMyActiveTicket" 
                  rows="1" 
                  class="flex-1 p-3 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 bg-slate-50 disabled:opacity-50 text-sm resize-none" 
                  :placeholder="isMyActiveTicket ? 'Наберите ответ пользователю...' : 'Возьмите этот тикет в работу, чтобы отвечать...'"
                  @keydown.enter.prevent="handleSendMessage"
                ></textarea>
                <button 
                  type="submit" 
                  :disabled="!isMyActiveTicket || !inputMessage.trim()" 
                  class="bg-blue-600 hover:bg-blue-700 text-white p-3 rounded-xl shadow transition-all disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" class="w-5 h-5"><path stroke-linecap="round" stroke-linejoin="round" d="M6 12 3.269 3.125A59.769 59.769 0 0 1 21.485 12 59.768 59.768 0 0 1 3.27 20.875L5.999 12Zm0 0h7.5" /></svg>
                </button>
              </form>
            </div>
          </div>

          <div v-if="activeTicket" class="w-72 bg-white border-l border-slate-200 p-4 flex flex-col h-full shrink-0">
            <h4 class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">Внутренние заметки</h4>
            <textarea 
              v-model="internalNote"
              class="w-full flex-1 p-3 bg-amber-50/60 border border-amber-100 rounded-xl text-xs font-sans text-amber-900 focus:outline-none focus:ring-1 focus:ring-amber-300 resize-none leading-relaxed" 
              placeholder="Здесь отображаются или сохраняются внутренние комментарии по клиенту..."
            ></textarea>
            <button @click="saveInternalNote" class="w-full mt-2 bg-amber-600 hover:bg-amber-700 text-white font-medium py-2 rounded-lg text-xs shadow-sm transition-all">
              Сохранить заметку
            </button>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue';
import { io } from 'socket.io-client';

// Константы и состояние
const API_BASE = "http://localhost:8000";
const HARDCODED_DEPARTMENT_ID = "7704b240-083c-4023-8b3d-cd63b8f47391";

const token = ref(localStorage.getItem("operator_token"));
const currentOperatorId = ref(null);
let socket = null;

const loginForm = ref({ email: 'operator@test.com', password: 'password123' });
const currentTab = ref('pending'); // 'pending' | 'my'
const ticketsCache = ref([]);
const activeTicketId = ref(null);

const chatMessages = ref([]);
const inputMessage = ref('');
const internalNote = ref('');
const isLoadingHistory = ref(false);
const chatContainer = ref(null);

// Вычисляемые свойства (Замена фильтраций из ванильного JS)
const isAuthenticated = computed(() => !!token.value);

const pendingTickets = computed(() => 
  ticketsCache.value.filter(t => t.status === 'pending_operator')
);

const myTickets = computed(() => 
  ticketsCache.value.filter(t => t.status === 'operator_active' && t.operator_id === currentOperatorId.value)
);

const displayedTickets = computed(() => 
  currentTab.value === 'pending' ? pendingTickets.value : myTickets.value
);

const activeTicket = computed(() => 
  ticketsCache.value.find(t => t.id === activeTicketId.value) || null
);

const isMyActiveTicket = computed(() => 
  activeTicket.value?.status === 'operator_active' && activeTicket.value?.operator_id === currentOperatorId.value
);


// Утилиты
const parseOperatorIdFromToken = (jwtToken) => {
  try {
    const base64Url = jwtToken.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(atob(base64).split('').map(c => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2)).join(''));
    return JSON.parse(jsonPayload).sub;
  } catch (e) {
    return null;
  }
};

const getHeaders = () => ({
  "Content-Type": "application/json",
  "Authorization": `Bearer ${token.value}`
});

const formatTime = (isoString) => {
  if (!isoString) return '';
  return new Date(isoString).toLocaleTimeString();
};

const scrollToBottom = async () => {
  await nextTick();
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight;
  }
};

// API Вызовы и Логика
const handleLogin = async () => {
  try {
    const response = await fetch(`${API_BASE}/api/v1/auth/operator/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: loginForm.value.email, password: loginForm.value.password })
    });
    
    if (!response.ok) throw new Error("Неверный логин или пароль");
    const data = await response.json();
    
    token.value = data.access_token;
    localStorage.setItem("operator_token", token.value);
    
    initApp();
  } catch (err) {
    alert(err.message);
  }
};

const handleLogout = () => {
  localStorage.removeItem("operator_token");
  token.value = null;
  if (socket) socket.disconnect();
};

const loadTickets = async () => {
  if (!token.value) return;
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets?department_id=${HARDCODED_DEPARTMENT_ID}`, { headers: getHeaders() });
    if(response.status === 401) return handleLogout();
    
    const allTickets = await response.json();
    ticketsCache.value = allTickets.filter(t => t.status === 'pending_operator' || t.status === 'operator_active');
  } catch (e) {
    console.error("Ошибка обновления списков задач:", e);
  }
};

const selectTicket = async (ticketId) => {
  activeTicketId.value = ticketId;
  const ticket = ticketsCache.value.find(t => t.id === ticketId);
  if (!ticket) return;

  internalNote.value = ticket.note || '';
  
  if(socket && socket.connected) {
    socket.emit('join_ticket', { ticket_id: ticketId });
  }

  isLoadingHistory.value = true;
  chatMessages.value = [];
  
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${ticketId}/history`, { headers: getHeaders() });
    if(response.ok) {
      const history = await response.json();
      chatMessages.value = history; // Предполагаем, что сервер отдает массив объектов {sender_type, text}
    }
  } catch (e) {
    console.error("Ошибка инициализации истории", e);
  } finally {
    isLoadingHistory.value = false;
    scrollToBottom();
  }
};

const claimTicket = async () => {
  if (!activeTicketId.value) return;
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/claim`, { method: "POST", headers: getHeaders() });
    if(response.ok) {
      await loadTickets();
      currentTab.value = 'my';
      await selectTicket(activeTicketId.value);
    }
  } catch(e) { 
    alert("Ошибка перехвата задачи"); 
  }
};

const changePriority = async (val) => {
  if (!activeTicketId.value) return;
  try {
    await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/priority`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ priority: parseInt(val) })
    });
    // Локальное обновление кэша для отзывчивости интерфейса
    const ticket = ticketsCache.value.find(t => t.id === activeTicketId.value);
    if(ticket) ticket.priority = parseInt(val);
  } catch(e) { console.error(e); }
};

const saveInternalNote = async () => {
  if (!activeTicketId.value) return;
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/add_note`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ note: internalNote.value })
    });
    if (response.ok) {
      alert("Заметка обновлена");
      const ticket = ticketsCache.value.find(t => t.id === activeTicketId.value);
      if (ticket) ticket.note = internalNote.value;
    }
  } catch(e) { console.error(e); }
};

const promptTransfer = async () => {
  const depId = prompt("Введите UUID целевого департамента:");
  if (!depId) return;
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/transfer`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ department_id: depId })
    });
    if(response.ok) {
      alert("Тикет передан на другой департамент.");
      activeTicketId.value = null;
      await loadTickets();
    }
  } catch(e) { 
    alert("Неверный UUID или ошибка сервера"); 
  }
};

const closeTicket = async () => {
  if (!activeTicketId.value || !confirm("Закрыть обращение клиента?")) return;
  try {
    const response = await fetch(`${API_BASE}/api/v1/tickets/${activeTicketId.value}/close`, { method: "POST", headers: getHeaders() });
    if(response.ok) {
      activeTicketId.value = null;
      await loadTickets();
    }
  } catch(e) { console.error(e); }
};

const handleSendMessage = () => {
  const text = inputMessage.value.trim();
  if (!text || !activeTicketId.value) return;

  socket.emit('send_message', {
    ticket_id: activeTicketId.value,
    text: text
  });

  inputMessage.value = '';
};

// Инициализация Socket.io
const initSocket = () => {
  if (socket) socket.disconnect();

  socket = io(API_BASE, {
    auth: { token: token.value },
    transports: ['websocket']
  });

  socket.on('connect', () => {
    if (activeTicketId.value) {
      socket.emit('join_ticket', { ticket_id: activeTicketId.value });
    }
    socket.emit('join_department', { department_id: HARDCODED_DEPARTMENT_ID });
  });

  socket.on('chat_message', (payload) => {
    if (payload.ticket_id === activeTicketId.value) {
      // Удаляем стримовое сообщение, если оно было
      chatMessages.value = chatMessages.value.filter(m => !m.isStream);
      chatMessages.value.push({ sender_type: payload.sender_type, text: payload.text });
      scrollToBottom();
    }
  });

  socket.on('stream_chunk', (payload) => {
    if (payload.ticket_id === activeTicketId.value) {
      // Ищем, есть ли уже активный стрим
      let streamMsg = chatMessages.value.find(m => m.isStream);
      
      if (!streamMsg) {
        streamMsg = { sender_type: 'ai', text: '', isStream: true };
        chatMessages.value.push(streamMsg);
      }
      
      streamMsg.text += payload.chunk;
      scrollToBottom();
    }
  });

  socket.on('ticket_update', (payload) => {
    if (activeTicketId.value && payload.ticket_id === activeTicketId.value) {
      const ticket = ticketsCache.value.find(t => t.id === activeTicketId.value);
      if (ticket && payload.status) {
        ticket.status = payload.status;
      }
    }
    loadTickets(); 
  });
};

const initApp = async () => {
  if (!token.value) return;
  
  currentOperatorId.value = parseOperatorIdFromToken(token.value);
  initSocket();
  await loadTickets();
};

// Lifecycle
onMounted(() => {
  if (token.value) {
    initApp();
  }
});

</script>

<style scoped>
/* Кастомные скроллбары для Vue-компонента */
::-webkit-scrollbar { 
  width: 6px; 
  height: 6px; 
}
::-webkit-scrollbar-track { 
  background: transparent; 
}
::-webkit-scrollbar-thumb { 
  background: #cbd5e1; 
  border-radius: 4px; 
}
::-webkit-scrollbar-thumb:hover { 
  background: #94a3b8; 
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(5px); }
  to { opacity: 1; transform: translateY(0); }
}
.animate-fade-in {
  animation: fadeIn 0.2s ease-out forwards;
}
</style>