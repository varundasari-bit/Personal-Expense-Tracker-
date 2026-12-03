const currency = new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 2,
});
const state = { expenses: [], savings: [], categories: [] };
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
let toastTimer;
let recommendationRun = 0;

function money(value) {
  return currency.format(Number(value || 0));
}

function escapeHTML(value) {
  return String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character]);
}

function localISODate(date = new Date()) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
}

function displayDate(value) {
  const parsed = new Date(`${value}T12:00:00`);
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric',
  }).format(parsed);
}

function toast(message, error = false) {
  const element = $('#toast');
  element.textContent = message;
  element.classList.toggle('is-error', error);
  element.classList.add('is-visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove('is-visible'), 2800);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Something went wrong.');
  return data;
}

async function refreshState() {
  const data = await api('/api/state');
  state.expenses = data.expenses;
  state.savings = data.savings;
  state.categories = data.categories;
  renderExpenses();
  renderSavings();
}

function showPage(page) {
  const isSavings = page === 'savings';
  $('#expenses-view').hidden = isSavings;
  $('#savings-view').hidden = !isSavings;
  $('#expenses-view').classList.toggle('is-visible', !isSavings);
  $('#savings-view').classList.toggle('is-visible', isSavings);
  $('#current-section').textContent = isSavings ? 'Savings' : 'Expenses';
  $$('[data-page]').forEach((button) => {
    const active = button.dataset.page === page;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-current', active ? 'page' : 'false');
  });
  history.replaceState(null, '', `#${page}`);
}

function visibleExpenses() {
  const query = $('#expense-search').value.trim().toLocaleLowerCase();
  const category = $('#category-filter').value;
  const period = $('#period-filter').value;
  const today = new Date();
  const monthStart = new Date(today.getFullYear(), today.getMonth(), 1);
  const yearStart = new Date(today.getFullYear(), 0, 1);
  const thirtyDaysAgo = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 29);
  return state.expenses.filter((row) => {
    const date = new Date(`${row.date}T12:00:00`);
    const matchesPeriod = period === 'all'
      || (period === 'month' && date >= monthStart)
      || (period === 'year' && date >= yearStart)
      || (period === '30' && date >= thirtyDaysAgo);
    const matchesCategory = category === 'all' || row.category === category;
    const matchesQuery = !query
      || `${row.description} ${row.category}`.toLocaleLowerCase().includes(query);
    return matchesPeriod && matchesCategory && matchesQuery;
  }).sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
}

function updateCategoryFilter() {
  const select = $('#category-filter');
  const previous = select.value;
  select.innerHTML = '<option value="all">All categories</option>' + state.categories
    .map((category) => `<option value="${escapeHTML(category)}">${escapeHTML(category)}</option>`).join('');
  if (state.categories.includes(previous)) select.value = previous;
}

function renderExpenses() {
  updateCategoryFilter();
  const rows = visibleExpenses();
  const total = rows.reduce((sum, row) => sum + Number(row.amount), 0);
  const monthKey = localISODate().slice(0, 7);
  const monthlyTotal = state.expenses
    .filter((row) => row.date.startsWith(monthKey))
    .reduce((sum, row) => sum + Number(row.amount), 0);
  $('#month-total').textContent = money(monthlyTotal);
  $('#expense-count').textContent = rows.length.toLocaleString('en-IN');
  $('#average-expense').textContent = money(rows.length ? total / rows.length : 0);
  $('#largest-expense').textContent = money(rows.length ? Math.max(...rows.map((row) => Number(row.amount))) : 0);
  $('#month-caption').textContent = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric' }).format(new Date());
  $('#expense-results-count').textContent = `${rows.length.toLocaleString('en-IN')} ${rows.length === 1 ? 'expense' : 'expenses'}`;

  const tbody = $('#expense-rows');
  tbody.innerHTML = rows.map((row) => `
    <tr>
      <td><span class="expense-title">${escapeHTML(row.description || 'No description')}</span></td>
      <td><span class="category-pill">${escapeHTML(row.category)}</span></td>
      <td>${escapeHTML(displayDate(row.date))}</td>
      <td class="amount-cell">${escapeHTML(money(row.amount))}</td>
      <td><div class="row-actions"><button class="row-action" type="button" data-edit="${row.id}">Edit</button><button class="row-action delete" type="button" data-delete="${row.id}">Delete</button></div></td>
    </tr>`).join('');
  $('#expenses-empty').classList.toggle('hidden', rows.length > 0);
  tbody.closest('.table-wrap').classList.toggle('has-empty', rows.length === 0);
  renderCategoryBreakdown(rows, total);
}

function renderCategoryBreakdown(rows, total) {
  const groups = new Map();
  rows.forEach((row) => groups.set(row.category, (groups.get(row.category) || 0) + Number(row.amount)));
  const entries = [...groups.entries()].sort((a, b) => b[1] - a[1]);
  $('#category-breakdown').innerHTML = entries.length
    ? entries.map(([name, amount]) => `
      <div class="category-row">
        <div class="category-row-top"><span>${escapeHTML(name)}</span><span class="category-amount">${escapeHTML(money(amount))} <small>${total ? `${(amount / total * 100).toFixed(0)}%` : ''}</small></span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${total ? amount / total * 100 : 0}%"></div></div>
      </div>`).join('')
    : '<div class="empty-inline">Category totals will appear when you add expenses.</div>';
}

function renderSavings() {
  const balance = state.savings.reduce((sum, row) => sum + (row.action === 'Added' ? 1 : -1) * Number(row.amount), 0);
  const added = state.savings.filter((row) => row.action === 'Added').reduce((sum, row) => sum + Number(row.amount), 0);
  const spent = state.savings.filter((row) => row.action === 'Spent').reduce((sum, row) => sum + Number(row.amount), 0);
  $('#savings-balance').textContent = money(balance);
  $('#savings-added').textContent = money(added);
  $('#savings-spent').textContent = money(spent);
  const activity = [...state.savings].sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
  $('#savings-activity').innerHTML = activity.map((row) => {
    const isSpent = row.action === 'Spent';
    return `<div class="activity-row">
      <div class="activity-main"><span class="activity-symbol ${isSpent ? 'is-spent' : ''}">${isSpent ? '↘' : '↗'}</span>
        <div><div class="activity-description">${escapeHTML(row.description || (isSpent ? 'Purchase' : 'Savings deposit'))}</div><div class="activity-date">${escapeHTML(displayDate(row.date))}</div></div>
      </div>
      <span class="activity-amount ${isSpent ? 'is-spent' : ''}">${isSpent ? '−' : '+'}${escapeHTML(money(row.amount))}</span>
    </div>`;
  }).join('');
  $('#savings-empty').classList.toggle('hidden', activity.length > 0);
  updateRecommendation(balance);
}

async function updateRecommendation(balance) {
  const price = Number($('#planned-cost').value);
  const reserve = Math.max(0, Number($('#savings-reserve').value) || 0);
  const result = $('#purchase-result');
  const recordButton = $('#record-purchase');
  recommendationRun += 1;
  const thisRun = recommendationRun;
  recordButton.disabled = !price || price > balance;
  if (!price || price < 0) {
    result.className = 'purchase-result';
    result.innerHTML = '<span class="result-mark">?</span><span>Enter a price to check your savings.</span>';
    return;
  }
  try {
    const prediction = await api('/api/recommend', {
      method: 'POST', body: JSON.stringify({ balance, price, reserve }),
    });
    if (thisRun !== recommendationRun) return;
    const remaining = balance - price;
    if (prediction.buy) {
      result.className = 'purchase-result is-buy';
      result.innerHTML = `<span class="result-mark">✓</span><span>Buy — ${escapeHTML(money(remaining))} will remain.</span>`;
    } else {
      result.className = 'purchase-result is-wait';
      let reason = price > balance
        ? `It is ${money(price - balance)} above your savings.`
        : `It would leave less than your ${money(reserve)} reserve.`;
      result.innerHTML = `<span class="result-mark">!</span><span>Don't buy — ${escapeHTML(reason)}</span>`;
    }
  } catch (error) {
    result.className = 'purchase-result is-wait';
    result.textContent = error.message;
  }
}

function setExpenseCategoryOptions(selected = '') {
  const select = $('#expense-form [name="category"]');
  const options = [...new Set([...state.categories, 'Food', 'Travel', 'Shopping', 'Bills', 'Entertainment', 'Health', 'Other'])].sort();
  select.innerHTML = options.map((item) => `<option value="${escapeHTML(item)}">${escapeHTML(item)}</option>`).join('');
  if (selected && options.includes(selected)) select.value = selected;
}

function openExpenseDialog(expense = null) {
  const form = $('#expense-form');
  form.reset();
  setExpenseCategoryOptions(expense?.category || 'Food');
  form.elements.id.value = expense ? expense.id : '';
  form.elements.description.value = expense?.description || '';
  form.elements.amount.value = expense ? expense.amount : '';
  form.elements.date.value = expense?.date || localISODate();
  $('#expense-dialog-title').textContent = expense ? 'Edit expense' : 'Add an expense';
  $('#expense-dialog').showModal();
}

function downloadCSV() {
  const rows = visibleExpenses();
  const fields = ['date', 'description', 'category', 'amount'];
  const cell = (value) => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const content = [fields.join(','), ...rows.map((row) => fields.map((field) => cell(row[field])).join(','))].join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([content], { type: 'text/csv;charset=utf-8' }));
  link.download = 'expenses.csv';
  link.click();
  URL.revokeObjectURL(link.href);
}

$$('[data-page]').forEach((button) => button.addEventListener('click', () => showPage(button.dataset.page)));
$('#today-label').textContent = new Intl.DateTimeFormat('en-IN', { weekday: 'short', day: 'numeric', month: 'short' }).format(new Date());
$('#open-expense-form').addEventListener('click', () => openExpenseDialog());
$$('[data-close-dialog]').forEach((button) => button.addEventListener('click', () => $('#expense-dialog').close()));
$('#expense-dialog').addEventListener('click', (event) => {
  if (event.target === $('#expense-dialog')) $('#expense-dialog').close();
});
$('#expense-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    description: form.elements.description.value,
    amount: Number(form.elements.amount.value),
    date: form.elements.date.value,
    category: form.elements.category.value,
  };
  const id = form.elements.id.value;
  try {
    await api(id ? `/api/expenses/${id}` : '/api/expenses', {
      method: id ? 'PUT' : 'POST', body: JSON.stringify(payload),
    });
    $('#expense-dialog').close();
    toast(id ? 'Expense updated.' : 'Expense saved.');
    await refreshState();
  } catch (error) { toast(error.message, true); }
});

$('#expense-rows').addEventListener('click', async (event) => {
  const editButton = event.target.closest('[data-edit]');
  const deleteButton = event.target.closest('[data-delete]');
  if (editButton) {
    const expense = state.expenses.find((row) => row.id === Number(editButton.dataset.edit));
    if (expense) openExpenseDialog(expense);
  }
  if (deleteButton) {
    const id = Number(deleteButton.dataset.delete);
    if (!window.confirm('Delete this expense? This action cannot be undone.')) return;
    try {
      await api(`/api/expenses/${id}`, { method: 'DELETE' });
      toast('Expense deleted.');
      await refreshState();
    } catch (error) { toast(error.message, true); }
  }
});

$('#savings-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  try {
    await api('/api/savings', { method: 'POST', body: JSON.stringify({
      amount: Number(form.elements.amount.value),
      description: form.elements.description.value,
      action: 'Added', date: localISODate(),
    }) });
    form.reset();
    toast('Money added to savings.');
    await refreshState();
  } catch (error) { toast(error.message, true); }
});

$('#record-purchase').addEventListener('click', async () => {
  const amount = Number($('#planned-cost').value);
  if (!amount) return;
  try {
    await api('/api/savings', { method: 'POST', body: JSON.stringify({
      amount, action: 'Spent', date: localISODate(),
      description: $('#planned-item').value.trim() || 'Purchase',
    }) });
    toast('Purchase recorded from savings.');
    $('#planned-cost').value = '';
    await refreshState();
  } catch (error) { toast(error.message, true); }
});

['#planned-cost', '#savings-reserve'].forEach((selector) => {
  $(selector).addEventListener('input', () => updateRecommendation(
    state.savings.reduce((sum, row) => sum + (row.action === 'Added' ? 1 : -1) * Number(row.amount), 0),
  ));
});
['#expense-search', '#period-filter', '#category-filter'].forEach((selector) => {
  $(selector).addEventListener(selector === '#expense-search' ? 'input' : 'change', renderExpenses);
});
$('#download-csv').addEventListener('click', downloadCSV);

const requestedPage = location.hash === '#savings' ? 'savings' : 'expenses';
showPage(requestedPage);
refreshState().catch((error) => toast(`Could not load tracker data: ${error.message}`, true));
