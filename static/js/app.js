let currentUser = null;
let currentToken = null;
let expenses = [];
let categories = [];
let chart = null;
let currentMonth = new Date().toISOString().slice(0, 7);
let salarioMensual = 0;

// console.log('🚀 Aplicación inicializada');
// console.log('📅 Mes actual:', currentMonth);
// console.log('🔗 API Base:', API_BASE);

const API_BASE = '/api';

document.addEventListener('DOMContentLoaded', function() {
    checkAuthStatus();
    setupEventListeners();
    initializeApp();
});

function initializeApp() {
    document.getElementById('expense-fecha').valueAsDate = new Date();
    document.getElementById('month-select').value = currentMonth;
    document.getElementById('salario-fecha').valueAsDate = new Date();
}

function setupEventListeners() {
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
    document.getElementById('expense-form').addEventListener('submit', addExpense);
    document.getElementById('salario-form').addEventListener('submit', setSalario);
    document.getElementById('month-select').addEventListener('change', handleMonthChange);
    document.getElementById('logout-btn').addEventListener('click', handleLogout);
    
    document.getElementById('show-register').addEventListener('click', (e) => {
        e.preventDefault();
        showScreen('register');
    });
    
    document.getElementById('show-login').addEventListener('click', (e) => {
        e.preventDefault();
        showScreen('login');
    });
}

function checkAuthStatus() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');
    
    console.log('🔐 Estado de autenticación:', { token: !!token, user: !!user });
    
    if (token && user) {
        currentToken = token;
        currentUser = JSON.parse(user);
        console.log('👤 Usuario autenticado:', currentUser);
        showScreen('app');
        loadAppData();
    } else {
        console.log('🔓 Usuario no autenticado, mostrando login');
        showScreen('login');
    }
}

function showScreen(screenName) {
    document.querySelectorAll('.screen').forEach(screen => {
        screen.classList.remove('active');
    });
    document.getElementById(screenName + '-screen').classList.add('active');
    
    if (screenName === 'app') {
        document.getElementById('user-name').textContent = currentUser.nombre;
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    
    try {
        showLoading('Iniciando sesión...');
        const response = await fetch(API_BASE + '/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            currentToken = data.token;
            currentUser = data.user;
            localStorage.setItem('token', currentToken);
            localStorage.setItem('user', JSON.stringify(currentUser));
            showScreen('app');
            loadAppData();
            showNotification('¡Bienvenido!', 'Sesión iniciada correctamente', 'success');
        } else {
            showNotification('Error', data.error, 'error');
        }
    } catch (error) {
        hideLoading();
        showNotification('Error', 'Error de conexión con el servidor', 'error');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const nombre = document.getElementById('reg-nombre').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    
    try {
        showLoading('Creando cuenta...');
        const response = await fetch(API_BASE + '/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nombre, email, password })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            showNotification('¡Éxito!', data.message, 'success');
            showScreen('login');
            document.getElementById('register-form').reset();
        } else {
            showNotification('Error', data.error, 'error');
        }
    } catch (error) {
        hideLoading();
        showNotification('Error', 'Error de conexión', 'error');
    }
}

function handleLogout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    currentToken = null;
    currentUser = null;
    showScreen('login');
    showNotification('Sesión cerrada', 'Has cerrado sesión correctamente', 'info');
}

async function loadAppData() {
    try {
        console.log('🔄 Cargando datos de la aplicación...');
        
        // Cargar en secuencia para evitar race conditions
        await loadSalario();
        console.log('✅ Salario cargado');
        
        await loadCategories();
        console.log('✅ Categorías cargadas');
        
        await loadExpenses();
        console.log('✅ Gastos cargados');
        
        await loadSummary();
        console.log('✅ Resumen cargado');
        
    } catch (error) {
        console.error('❌ Error cargando datos:', error);
        showNotification('Error', 'Error al cargar los datos', 'error');
    }
}

async function loadSalario() {
    try {
        const response = await fetch(API_BASE + '/ingresos', {
            headers: { 'Authorization': 'Bearer ' + currentToken }
        });
        
        if (response.ok) {
            const data = await response.json();
            salarioMensual = data.salario_mensual;
            document.getElementById('salario-input').value = salarioMensual;
        }
    } catch (error) {
        console.error('Error cargando salario:', error);
    }
}

async function setSalario(e) {
    e.preventDefault();
    const salario = parseFloat(document.getElementById('salario-input').value);
    
    if (!salario || salario < 0) {
        showNotification('Error', 'Ingresa un salario válido', 'error');
        return;
    }
    
    try {
        showLoading('Actualizando salario...');
        const response = await fetch(API_BASE + '/ingresos', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + currentToken
            },
            body: JSON.stringify({ salario_mensual: salario })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            salarioMensual = salario;
            showNotification('¡Perfecto!', 'Salario actualizado correctamente', 'success');
            
            // CORRECCIÓN: Actualizar el resumen después de cambiar el salario
            await loadSummary(); // Esto actualiza las tarjetas con los nuevos cálculos
            
        } else {
            showNotification('Error', data.error, 'error');
        }
    } catch (error) {
        hideLoading();
        showNotification('Error', 'Error de conexión', 'error');
    }
}

async function loadCategories() {
    try {
        const response = await fetch(API_BASE + '/categorias-gastos', {
            headers: { 'Authorization': 'Bearer ' + currentToken }
        });
        
        if (response.ok) {
            categories = await response.json();
            const select = document.getElementById('expense-categoria');
            select.innerHTML = '<option value="">Selecciona una categoría</option>';
            categories.forEach(cat => {
                const option = document.createElement('option');
                option.value = cat.id;
                option.textContent = cat.nombre;
                select.appendChild(option);
            });
        }
    } catch (error) {
        showNotification('Error', 'Error al cargar categorías', 'error');
    }
}

async function loadExpenses() {
    try {
        showLoading('Cargando gastos...');
        const response = await fetch(API_BASE + '/gastos?month=' + currentMonth, {
            headers: { 'Authorization': 'Bearer ' + currentToken }
        });
        
        if (response.ok) {
            expenses = await response.json();
            renderExpenses();
        }
        hideLoading();
    } catch (error) {
        hideLoading();
        showNotification('Error', 'Error al cargar gastos', 'error');
    }
}

async function loadSummary() {
    try {
        console.log('📊 Cargando resumen para el mes:', currentMonth);
        
        const url = API_BASE + '/resumen?month=' + currentMonth;
        console.log('🔗 URL del resumen:', url);

        const response = await fetch(url, {
            headers: { 'Authorization': 'Bearer ' + currentToken }
        });

        const text = await response.text();
        console.log('🧾 Respuesta del resumen (raw):', text);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const summary = JSON.parse(text);
        console.log('📈 Datos del resumen (parseados):', summary);

        updateSummaryCards(summary);
        updateChart(summary.gastos_por_categoria);

    } catch (error) {
        console.error('❌ Error cargando resumen:', error);
        showNotification('Error', 'Error al cargar el resumen financiero', 'error');
    }
}


function renderExpenses() {
    const expenseList = document.getElementById('expense-list');
    const emptyState = document.getElementById('empty-state');
    const expenseCount = document.getElementById('expense-count');
    
    expenseList.innerHTML = '';
    
    if (expenses.length === 0) {
        emptyState.style.display = 'block';
        expenseCount.textContent = '0';
    } else {
        emptyState.style.display = 'none';
        expenseCount.textContent = expenses.length;
        
        expenses.forEach(expense => {
            const li = document.createElement('li');
            li.className = 'expense-item';
            li.innerHTML = `
                <div class="expense-info">
                    <div class="expense-concepto">${expense.concepto}</div>
                    <small>${formatDate(expense.fecha)}</small>
                    ${expense.descripcion ? `<div class="expense-descripcion">${expense.descripcion}</div>` : ''}
                </div>
                <span class="expense-categoria" style="background-color: ${expense.color}20; color: ${expense.color}; border: 1px solid ${expense.color}">
                    ${expense.categoria}
                </span>
                <div class="expense-monto" style="color: ${expense.monto > 1000 ? '#f72585' : '#3a0ca3'}">
                    $${expense.monto.toFixed(2)}
                </div>
                <div class="expense-actions">
                    <button class="danger" onclick="deleteExpense(${expense.id})">
                        <i class="fas fa-trash"></i> Eliminar
                    </button>
                </div>
            `;
            expenseList.appendChild(li);
        });
    }
}

async function addExpense(e) {
    e.preventDefault();
    
    const concepto = document.getElementById('expense-concepto').value.trim();
    const monto = parseFloat(document.getElementById('expense-monto').value);
    const categoria_id = parseInt(document.getElementById('expense-categoria').value);
    const fecha = document.getElementById('expense-fecha').value;
    
    console.log('Datos del gasto:', { concepto, monto, categoria_id, fecha });
    
    if (!concepto || isNaN(monto) || !categoria_id || !fecha) {
        showNotification('Error', 'Completa todos los campos obligatorios', 'error');
        return;
    }
    
    if (monto <= 0) {
        showNotification('Error', 'El monto debe ser mayor a 0', 'error');
        return;
    }
    
    try {
        showLoading('Agregando gasto...');
        const response = await fetch(API_BASE + '/gastos', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + currentToken
            },
            body: JSON.stringify({
                concepto,
                monto,
                categoria_id,
                fecha,
                descripcion: document.getElementById('expense-descripcion').value,
                esencial: document.getElementById('expense-esencial').checked
            })
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            showNotification('¡Gasto agregado!', `"${concepto}" se agregó correctamente`, 'success');
            document.getElementById('expense-form').reset();
            document.getElementById('expense-fecha').valueAsDate = new Date();
            
            // CORRECCIÓN: Actualizar TODOS los datos después de agregar el gasto
            await loadAppData(); // Esto actualiza gastos, salario y resumen
            
        } else {
            showNotification('Error', data.error || 'Error al agregar gasto', 'error');
        }
    } catch (error) {
        hideLoading();
        console.error('Error detallado:', error);
        showNotification('Error', 'Error de conexión con el servidor', 'error');
    }
}

async function deleteExpense(id) {
    if (!confirm('¿Estás seguro de que quieres eliminar este gasto?')) return;
    
    try {
        showLoading('Eliminando gasto...');
        const response = await fetch(API_BASE + '/gastos/' + id, {
            method: 'DELETE',
            headers: { 'Authorization': 'Bearer ' + currentToken }
        });
        
        const data = await response.json();
        hideLoading();
        
        if (data.success) {
            showNotification('Gasto eliminado', 'El gasto se eliminó correctamente', 'success');
            loadAppData();
        } else {
            showNotification('Error', 'No se pudo eliminar el gasto', 'error');
        }
    } catch (error) {
        hideLoading();
        showNotification('Error', 'Error de conexión', 'error');
    }
}

function handleMonthChange() {
    currentMonth = document.getElementById('month-select').value;
    loadAppData();
}

function updateSummaryCards(summary) {
    console.log('🎯 Actualizando tarjetas con:', summary);
    
    // Actualizar tarjeta de ingresos
    document.getElementById('total-income').textContent = '$' + (summary.salario_mensual || 0).toFixed(2);
    
    // Actualizar tarjeta de gastos
    document.getElementById('total-expenses').textContent = '$' + (summary.total_gastos || 0).toFixed(2);
    
    // Actualizar tarjeta de balance
    const balance = (summary.salario_mensual || 0) - (summary.total_gastos || 0);
    document.getElementById('monthly-balance').textContent = '$' + balance.toFixed(2);
    
    // Actualizar colores del balance
    const balanceElement = document.getElementById('monthly-balance');
    if (balance < 0) {
        balanceElement.style.color = 'var(--danger-color)';
    } else {
        balanceElement.style.color = 'var(--success-color)';
    }
    
    // Actualizar barra de progreso
    const porcentaje = summary.salario_mensual > 0 ? 
        ((summary.total_gastos || 0) / summary.salario_mensual * 100) : 0;
    
    document.getElementById('progress-fill').style.width = Math.min(porcentaje, 100) + '%';
    document.getElementById('progress-text').textContent = porcentaje.toFixed(1) + '% utilizado';
    
    console.log('✅ Tarjetas actualizadas correctamente');
}

function updateChart(categoryData) {
    const ctx = document.getElementById('category-chart').getContext('2d');
    
    if (chart) {
        chart.destroy();
    }
    
    if (!categoryData || categoryData.length === 0) {
        chart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Sin datos'],
                datasets: [{
                    data: [1],
                    backgroundColor: ['#f3f4f6'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '70%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    }
                }
            }
        });
        return;
    }
    
    const labels = categoryData.map(item => item.nombre);
    const data = categoryData.map(item => item.total);
    const colors = categoryData.map(item => item.color || '#4361ee');
    
    chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors,
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '70%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true,
                        font: {
                            size: 12
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = Math.round((value / total) * 100);
                            return `${label}: $${value.toFixed(2)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

function showNotification(title, message, type = 'success') {
    const notification = document.getElementById('notification');
    const titleEl = document.getElementById('notification-title');
    const messageEl = document.getElementById('notification-message');
    
    titleEl.textContent = title;
    messageEl.textContent = message;
    
    notification.className = 'notification ' + type;
    notification.classList.add('show');
    
    setTimeout(() => {
        hideNotification();
    }, 5000);
}

function hideNotification() {
    document.getElementById('notification').classList.remove('show');
}

function showLoading(message = 'Cargando...') {
    let loadingEl = document.getElementById('loading');
    if (!loadingEl) {
        loadingEl = document.createElement('div');
        loadingEl.id = 'loading';
        loadingEl.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.5);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 9999;
            color: white;
            font-size: 1.2rem;
        `;
        document.body.appendChild(loadingEl);
    }
    loadingEl.innerHTML = `
        <div style="text-align: center; background: white; padding: 2rem; border-radius: 12px; color: #333;">
            <div class="fas fa-spinner fa-spin" style="font-size: 2rem; margin-bottom: 1rem;"></div>
            <div>${message}</div>
        </div>
    `;
}

function hideLoading() {
    const loadingEl = document.getElementById('loading');
    if (loadingEl) {
        loadingEl.remove();
    }
}

function formatDate(dateString) {
    return new Date(dateString).toLocaleDateString('es-ES', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}