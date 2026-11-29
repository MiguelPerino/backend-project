const searchInput = document.getElementById("search-input");
const searchButton = document.getElementById("search-button");
const productGrid = document.getElementById("product-grid");
const loginForm = document.getElementById("login-form");
const account = document.getElementById("account");
const accountName = document.getElementById("account-name");
const accountStatus = document.getElementById("account-status");
const logoutButton = document.getElementById("logout-button");
const productForm = document.getElementById("product-form");
const productStatus = document.getElementById("product-status");
let latestSearch = 0;


function showAccount(user) {
    loginForm.hidden = Boolean(user);
    account.hidden = !user;
    productForm.hidden = !user;
    accountName.textContent = user ? `Conectado como ${user.name} (${user.login})` : "";
}


async function requestJson(path, options) {
    const response = await fetch(path, { credentials: "same-origin", ...options });
    const data = await response.json();

    if (!response.ok) {
        if (response.status === 401 && path !== "/login") {
            showAccount(null);
            if (path === "/me") return null;
            accountStatus.textContent = data.error || "Entre novamente para continuar.";
        }
        throw new Error(data.error || "Não foi possível concluir a solicitação.");
    }

    return data;
}


function createProductCard(product) {
    const card = document.createElement("article");
    card.classList.add("product-card");

    const image = document.createElement("img");
    image.src = `imgs/${encodeURIComponent(product.image)}`;
    image.alt = product.name;
    image.className = "product-image";

    const name = document.createElement("h3");
    name.textContent = product.name;
    const description = document.createElement("p");
    description.textContent = String(product.description);
    const price = document.createElement("strong");
    price.textContent = `R$ ${product.price}`;
    const stock = document.createElement("span");
    stock.textContent = `Estoque: ${product.stock}`;
    const seller = document.createElement("span");
    seller.className = "seller-name";
    seller.textContent = `Vendedor: ${product.seller}`;
    card.append(image, name, description, price, stock, seller);

    return card;
}


// mostra uma mensagem no lugar dos cards (sem resultado ou erro)
function showMessage(text) {
    const message = document.createElement("p");
    message.className = "message";
    message.textContent = text;
    productGrid.replaceChildren(message);
}


// Desenha os cards na tela
function renderProducts(products) {
    productGrid.replaceChildren();

    if (products.length === 0) {
        showMessage("Nenhum peixe ou vendedor encontrado.");
        return;
    }

    products.forEach(product => {
        productGrid.appendChild(createProductCard(product));
    });
}


// Busca e desenha. É chamada ao abrir a página e ao pesquisar.
async function loadProducts(search = "") {
    const searchId = ++latestSearch;
    const query = search ? `?search=${encodeURIComponent(search)}` : "";
    try {
        const { products } = await requestJson(`/products${query}`);
        if (searchId === latestSearch) renderProducts(products);
    } catch {
        if (searchId === latestSearch) showMessage("Não foi possível carregar os produtos.");
    }
}


searchButton.addEventListener("click", () => {
    loadProducts(searchInput.value.trim());
});

// Também pesquisa ao apertar Enter
searchInput.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        loadProducts(searchInput.value.trim());
    }
});


loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    accountStatus.textContent = "";
    try {
        const { user } = await requestJson("/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(Object.fromEntries(new FormData(loginForm))),
        });
        loginForm.reset();
        showAccount(user);
        accountStatus.textContent = "Login realizado.";
    } catch (error) {
        accountStatus.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});


logoutButton.addEventListener("click", async () => {
    logoutButton.disabled = true;
    try {
        const { message } = await requestJson("/logout", { method: "POST" });
        showAccount(null);
        productForm.reset();
        productStatus.textContent = "";
        accountStatus.textContent = message;
    } catch (error) {
        accountStatus.textContent = error.message;
    } finally {
        logoutButton.disabled = false;
    }
});


productForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    productStatus.textContent = "";

    const fields = Object.fromEntries(new FormData(productForm));
    fields.stock = Number(fields.stock);
    try {
        const { product } = await requestJson("/products", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(fields),
        });
        productForm.reset();
        productStatus.textContent = `Produto cadastrado: ${product.name}.`;
        searchInput.value = "";
        await loadProducts();
    } catch (error) {
        productStatus.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});


requestJson("/me")
    .then((data) => showAccount(data?.user))
    .catch((error) => {
        showAccount(null);
        accountStatus.textContent = error.message;
    });

loadProducts();
