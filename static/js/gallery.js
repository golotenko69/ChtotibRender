document.querySelectorAll("[data-gallery]").forEach((gallery) => {
    const preview = gallery.querySelector(".product-detail__main-image");
    if (!preview) return;
    const thumbnails = gallery.querySelectorAll(".product-detail__thumbs a");
    thumbnails.forEach((link) => {
        link.addEventListener("click", (event) => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            event.preventDefault();
            preview.src = link.href;
            preview.alt = link.querySelector("img").alt;
            thumbnails.forEach((item) => item.removeAttribute("aria-current"));
            link.setAttribute("aria-current", "true");
        });
    });
});
