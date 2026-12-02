const form = document.getElementById("auth-form");
const errorMessage = document.getElementById("auth-error");
const endpoint = form.getAttribute("action");
const isRegistration = endpoint === "/register";

if (!isRegistration && new URLSearchParams(window.location.search).get("cadastro") === "sucesso") {
    document.getElementById("auth-success").textContent = "Cadastro realizado. Entre com seu login e senha.";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorMessage.textContent = "";

    if (window.location.protocol === "file:") {
        errorMessage.textContent = "Abra a aplicação pelo Flask em http://localhost:5000.";
        return;
    }

    const { confirmPassword, ...fields } = Object.fromEntries(new FormData(form));
    if (isRegistration && fields.password !== confirmPassword) {
        errorMessage.textContent = "As senhas precisam ser iguais.";
        form.elements.confirmPassword.focus();
        return;
    }

    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
        const response = await fetch(endpoint, {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(fields),
        });
        if (!response.ok) {
            const data = await response.json().catch(() => null);
            errorMessage.textContent = data?.error || (
                response.status === 404 || response.status === 405
                    ? "Abra a aplicação pelo servidor Flask e tente novamente."
                    : "O servidor não conseguiu concluir a solicitação."
            );
            button.disabled = false;
            return;
        }

        window.location.replace(isRegistration ? "/loja/login.html?cadastro=sucesso" : "/loja/");
    } catch {
        errorMessage.textContent = "Não foi possível conectar ao servidor. Tente novamente.";
        button.disabled = false;
    }
});
