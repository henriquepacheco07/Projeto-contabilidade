
const balanceEl = document.getElementById('balance');
const money_plus = document.getElementById('money-plus');
const money_minus = document.getElementById('money-minus');
const list = document.getElementById('list');
const form = document.getElementById('form');
const text = document.getElementById('text');
const amount = document.getElementById('amount');

let transactions = [];

// --- Função: Inicializar o Sistema ---
function init() {
    
    const savedTransactions = localStorage.getItem('transactions');
    
    if (savedTransactions) {
        transactions = JSON.parse(savedTransactions);
    } else {
        
        transactions = [
            { id: 1, text: 'Salário', amount: 5000, type: 'income' },
            { id: 2, text: 'Aluguel', amount: 1500, type: 'expense' },
            { id: 3, text: 'Supermercado', amount: 300, type: 'expense' }
        ];
    }

    updateUI();
}

// --- Função: Atualizar a Interface (HTML) ---
function updateUI() {
    // Limpa a lista atual
    list.innerHTML = '';

    // Calcula os valores
    const amounts = transactions.map(transaction => {
        // Se for despesa, força o número negativo
        return transaction.type === 'expense' ? -transaction.amount : transaction.amount;
    });

    const total = amounts.reduce((acc, item) => acc + item, 0).toFixed(2);
    
    const income = amounts
        .filter(item => item > 0)
        .reduce((acc, item) => acc + item, 0)
        .toFixed(2);
    
    const expense = amounts
        .filter(item => item < 0)
        .reduce((acc, item) => acc + Math.abs(item), 0)
        .toFixed(2);

    // Atualiza o HTML
    balanceEl.innerText = `R$ ${total}`;
    money_plus.innerText = `+ R$ ${income}`;
    money_minus.innerText = `- R$ ${expense}`;

    // Renderiza a lista de transações
    transactions.forEach(addTransactionDOM);
}

// --- Função: Adicionar Transação ao HTML ---
function addTransactionDOM(transaction) {
    // Define a cor e o sinal
    const sign = transaction.type === 'income' ? '+' : '-';
    const itemClass = transaction.type === 'income' ? 'plus' : 'minus';

    const item = document.createElement('li');

    // Adiciona a classe de cor
    item.classList.add('list__item');
    item.classList.add(itemClass);

    // Cria o HTML interno do item
    item.innerHTML = `
        ${transaction.text} 
        <span>${sign} R$ ${transaction.amount.toFixed(2)}</span>
        <button class="delete-btn" onclick="removeTransaction(${transaction.id})">x</button>
    `;

    list.appendChild(item);
}

// --- Função: Adicionar Nova Transação ---
function addTransaction(e) {
    e.preventDefault(); // Impede o recarregamento da página

    // Validação simples
    if (text.value.trim() === '' || amount.value.trim() === '') {
        alert('Por favor, preencha a descrição e o valor!');
        return;
    }

    // Cria o objeto da transação
    const transaction = {
        id: generateID(),
        text: text.value,
        amount: parseFloat(amount.value),
        type: document.querySelector('input[name="type"]:checked').value // Pega se é receita ou despesa
    };

    // Adiciona ao array
    transactions.push(transaction);

    // Atualiza a interface e o LocalStorage
    addTransactionDOM(transaction);
    updateLocalStorage();
    updateUI();

    // Limpa os campos do formulário
    text.value = '';
    amount.value = '';
}

// --- Função: Gerar ID Aleatório ---
function generateID() {
    return Math.floor(Math.random() * 100000000);
}

// --- Função: Remover Transação ---
function removeTransaction(id) {
    // Filtra o array para remover o item com o ID especificado
    transactions = transactions.filter(transaction => transaction.id !== id);
    
    // Atualiza o LocalStorage e a tela
    updateLocalStorage();
    updateUI();
}

// --- Função: Salvar no LocalStorage ---
function updateLocalStorage() {
    localStorage.setItem('transactions', JSON.stringify(transactions));
}

// --- Event Listeners (Ouvintes de Eventos) ---
form.addEventListener('submit', addTransaction);

// Inicia o app
init();