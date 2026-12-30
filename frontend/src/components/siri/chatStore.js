// Saves Siri conversations in this browser (per user) so "Recent chats" can reopen them.
// Nothing here is sent to the server. Photos are not stored, only their file names.
const MAX_CHATS = 15;
const keyFor = (userId) => `medibook.siri.chats.${userId || "guest"}`;

export function newChatId() {
  return `c${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}

export function loadChats(userId) {
  try {
    const raw = window.localStorage.getItem(keyFor(userId));
    const list = raw ? JSON.parse(raw) : [];
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

function persist(userId, list) {
  try {
    window.localStorage.setItem(keyFor(userId), JSON.stringify(list.slice(0, MAX_CHATS)));
  } catch {
    /* storage full or blocked: chats just won't be remembered */
  }
}

// Title = first thing the patient said
export function chatTitle(messages) {
  const first = messages.find((m) => m.role === "user");
  if (!first) return "";
  const text = first.text || first.attachment?.name || "";
  return text.length > 48 ? `${text.slice(0, 46)}…` : text;
}

export function saveChat(userId, id, messages) {
  if (!messages.some((m) => m.role === "user")) return loadChats(userId); // don't save empty chats
  const slim = messages.map((m) => (m.attachment ? { ...m, attachment: { ...m.attachment, preview: null } } : m));
  const list = loadChats(userId).filter((c) => c.id !== id);
  list.unshift({ id, title: chatTitle(messages), updated: Date.now(), count: messages.length, messages: slim });
  persist(userId, list);
  return list;
}

export function deleteChat(userId, id) {
  const list = loadChats(userId).filter((c) => c.id !== id);
  persist(userId, list);
  return list;
}
