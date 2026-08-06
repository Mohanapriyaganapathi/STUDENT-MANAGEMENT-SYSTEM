/* ====================================================================
   Advanced Student Management System — Frontend Interactions
   ==================================================================== */

document.addEventListener("DOMContentLoaded", () => {
    initSidebar();
    initFlashClose();
    initPasswordToggle();
    initCountUp();
    initTabs();
    initPhotoPreview();
    initCourseEdit();
    initFormLoading();
});

/* ---- Sidebar toggle (mobile) ---- */
function initSidebar() {
    const toggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");
    if (!toggle || !sidebar) return;
    toggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    document.addEventListener("click", (e) => {
        if (window.innerWidth <= 768 && !sidebar.contains(e.target) && !toggle.contains(e.target)) {
            sidebar.classList.remove("open");
        }
    });
}

/* ---- Flash message auto-dismiss ---- */
function initFlashClose() {
    document.querySelectorAll(".flash").forEach((flash) => {
        const close = flash.querySelector(".flash-close");
        if (close) close.addEventListener("click", () => fadeOut(flash));
        setTimeout(() => fadeOut(flash), 5000);
    });
}
function fadeOut(el) {
    el.style.transition = "opacity .4s, transform .4s";
    el.style.opacity = "0";
    el.style.transform = "translateY(-10px)";
    setTimeout(() => el.remove(), 400);
}

/* ---- Password visibility toggle ---- */
function initPasswordToggle() {
    document.querySelectorAll(".toggle-pw").forEach((btn) => {
        btn.addEventListener("click", () => {
            const input = btn.parentElement.querySelector("input");
            const icon = btn.querySelector("i");
            if (input.type === "password") {
                input.type = "text";
                icon.classList.replace("fa-eye", "fa-eye-slash");
            } else {
                input.type = "password";
                icon.classList.replace("fa-eye-slash", "fa-eye");
            }
        });
    });
}

/* ---- Animated count-up for stat cards ---- */
function initCountUp() {
    document.querySelectorAll(".stat-card").forEach((card) => {
        const target = parseFloat(card.dataset.target || "0");
        const suffix = card.dataset.suffix || "";
        const decimals = target % 1 !== 0 ? 1 : 0;
        const el = card.querySelector(".count-up");
        if (!el) return;
        animateCount(el, 0, target, 1200, decimals, suffix);
    });
}
function animateCount(el, start, end, duration, decimals, suffix) {
    const range = end - start;
    const startTime = performance.now();
    function step(now) {
        const progress = Math.min((now - startTime) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const value = start + range * eased;
        el.textContent = value.toFixed(decimals) + suffix;
        if (progress < 1) requestAnimationFrame(step);
        else el.textContent = end.toFixed(decimals) + suffix;
    }
    requestAnimationFrame(step);
}

/* ---- Tabs ---- */
function initTabs() {
    const tabs = document.querySelectorAll(".tab");
    const panels = document.querySelectorAll(".tab-panel");
    if (!tabs.length) return;
    tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            const target = tab.dataset.tab;
            tabs.forEach((t) => t.classList.remove("active"));
            panels.forEach((p) => p.classList.remove("active"));
            tab.classList.add("active");
            const panel = document.getElementById("tab-" + target);
            if (panel) panel.classList.add("active");
        });
    });
}

/* ---- Photo upload preview ---- */
function initPhotoPreview() {
    const input = document.getElementById("photoInput");
    if (!input) return;
    input.addEventListener("change", (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
            let preview = document.getElementById("photoPreview");
            if (!preview) {
                preview = document.createElement("img");
                preview.id = "photoPreview";
                preview.className = "upload-preview";
                input.parentElement.appendChild(preview);
            }
            preview.src = ev.target.result;
            preview.hidden = false;
        };
        reader.readAsDataURL(file);
    });
}

/* ---- Course inline edit toggle ---- */
function initCourseEdit() {
    document.querySelectorAll(".course-card .icon-btn").forEach((btn) => {
        if (btn.title === "Delete") return;
        btn.addEventListener("click", (e) => {
            const card = btn.closest(".course-card");
            const form = card.querySelector(".course-edit");
            if (form) form.style.display = form.style.display === "flex" ? "none" : "flex";
        });
    });
}

/* ---- Form loading overlay ---- */
function initFormLoading() {
    const overlay = createLoader();
    document.querySelectorAll("form").forEach((form) => {
        form.addEventListener("submit", () => {
            if (form.dataset.noLoader) return;
            overlay.classList.add("show");
            setTimeout(() => overlay.classList.remove("show"), 2000);
        });
    });
}
function createLoader() {
    const overlay = document.createElement("div");
    overlay.className = "loader-overlay";
    overlay.innerHTML = '<div class="loader"></div>';
    document.body.appendChild(overlay);
    return overlay;
}
