(() => {
    const panel = document.querySelector("#estimate");
    const grams = panel.querySelector("#grams");
    const count = panel.querySelector("[name=quantity]");
    const output = panel.querySelector("output");
    const price = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });

    function calculate() {
        const input = grams.value.trim().replace(",", ".");
        const units = Number(count.value);
        const weight = Number(input);
        const total = 150 + 7 * weight * units;
        if (!Number.isInteger(units) || units < 1 || units > 2147483647) {
            output.value = "Укажите целое количество от 1 шт.";
        } else if (!input) {
            output.value = units === 1 ? "Например, 50 г × 1 шт. ≈ 500 ₽" : "Введите вес одной модели";
        } else if (!/^\d+(?:\.\d+)?$/.test(input) || weight <= 0 || total > Number.MAX_SAFE_INTEGER / 100) {
            output.value = "Укажите положительный вес в граммах";
        } else {
            output.value = "За тираж ≈ " + price.format(total) + " ₽";
        }
    }

    panel.addEventListener("input", calculate);
    window.addEventListener("pageshow", calculate);
    calculate();
})();
