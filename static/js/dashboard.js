(function () {
    "use strict";

    document.addEventListener("DOMContentLoaded", function () {
        // Live preview for single-image file inputs (product/category images).
        document.querySelectorAll("[data-preview-input]").forEach(function (input) {
            var targetId = input.getAttribute("data-preview-input");
            var target = document.getElementById(targetId);
            if (!target) return;
            input.addEventListener("change", function () {
                var file = input.files && input.files[0];
                if (!file) return;
                var reader = new FileReader();
                reader.onload = function (e) {
                    target.src = e.target.result;
                    target.style.display = "block";
                };
                reader.readAsDataURL(file);
            });
        });

        // Auto-dismiss alerts.
        document.querySelectorAll(".dash-alert").forEach(function (el) {
            setTimeout(function () {
                el.style.transition = "opacity .3s ease";
                el.style.opacity = "0";
                setTimeout(function () { el.remove(); }, 300);
            }, 6000);
        });

        const sidebar = document.getElementById("staff-nav");
        const toggle = document.querySelector(".dash-topbar__burger");
        const dismiss = document.querySelector(".dash-dismiss");
        if (sidebar && toggle && dismiss) {
            function closeMenu() {
                sidebar.classList.remove("is-open");
                toggle.setAttribute("aria-expanded", "false");
                toggle.focus();
            }
            toggle.addEventListener("click", function () {
                sidebar.classList.add("is-open");
                toggle.setAttribute("aria-expanded", "true");
                sidebar.querySelector("a").focus();
            });
            dismiss.addEventListener("click", closeMenu);
            document.addEventListener("keydown", function (event) {
                if (event.key === "Escape" && sidebar.classList.contains("is-open")) closeMenu();
            });
        }
    });
})();
