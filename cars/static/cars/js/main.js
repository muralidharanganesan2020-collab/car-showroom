/* ==========================================================================
   APEX Motors — global interactions (navigation, alerts, filters, reveals)
   ========================================================================== */
(function () {
  "use strict";

  function init() {
    if (window.lucide) {
      window.lucide.createIcons();
    }
    initHeader();
    initMobileMenu();
    initAlerts();
    initFilterSidebar();
    initInquiryToggle();
    initReveal();
  }

  /* ---------- Sticky header shadow ---------- */
  function initHeader() {
    const header = document.getElementById("siteHeader");
    if (!header) return;
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* ---------- Mobile navigation ---------- */
  function initMobileMenu() {
    const button = document.getElementById("mobileMenuButton");
    const menu = document.getElementById("mobileMenu");
    if (!button || !menu) return;

    const openIcon = button.querySelector("[data-menu-open]");
    const closeIcon = button.querySelector("[data-menu-close]");

    const setOpen = (open) => {
      menu.classList.toggle("hidden", !open);
      button.setAttribute("aria-expanded", String(open));
      if (openIcon) openIcon.classList.toggle("hidden", open);
      if (closeIcon) closeIcon.classList.toggle("hidden", !open);
    };

    button.addEventListener("click", () => {
      setOpen(menu.classList.contains("hidden"));
    });

    menu.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => setOpen(false));
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !menu.classList.contains("hidden")) {
        setOpen(false);
        button.focus();
      }
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth >= 1024) setOpen(false);
    });
  }

  /* ---------- Flash messages ---------- */
  function initAlerts() {
    document.querySelectorAll("[data-alert]").forEach((alert) => {
      let timer = null;

      const dismiss = () => {
        if (timer) window.clearTimeout(timer);
        alert.style.transition = "opacity .25s ease, transform .25s ease";
        alert.style.opacity = "0";
        alert.style.transform = "translateY(-6px)";
        window.setTimeout(() => alert.remove(), 260);
      };

      const startTimer = () => {
        if (alert.dataset.autodismiss !== "true") return;
        timer = window.setTimeout(dismiss, 9000);
      };

      alert.querySelectorAll("[data-dismiss-alert]").forEach((button) => {
        button.addEventListener("click", dismiss);
      });

      alert.addEventListener("mouseenter", () => timer && window.clearTimeout(timer));
      alert.addEventListener("mouseleave", startTimer);
      alert.addEventListener("focusin", () => timer && window.clearTimeout(timer));
      alert.addEventListener("focusout", startTimer);

      startTimer();
    });
  }

  /* ---------- Mobile filter drawer on the inventory page ---------- */
  function initFilterSidebar() {
    const toggle = document.getElementById("filterToggle");
    const sidebar = document.getElementById("filterSidebar");
    if (!toggle || !sidebar) return;

    const label = toggle.querySelector("[data-filter-label]");

    toggle.addEventListener("click", () => {
      const willOpen = sidebar.classList.contains("hidden");
      sidebar.classList.toggle("hidden", !willOpen);
      toggle.setAttribute("aria-expanded", String(willOpen));
      if (label) label.textContent = willOpen ? "Hide filters" : "Filters";
      if (willOpen) {
        sidebar.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  }

  /* ---------- Show the date picker only for test-drive requests ---------- */
  function initInquiryToggle() {
    document.querySelectorAll("[data-inquiry-type]").forEach((select) => {
      const form = select.closest("form");
      if (!form) return;
      const wrap = form.querySelector("[data-preferred-date-wrap]");
      const dateInput = form.querySelector('[name="preferred_date"]');
      if (!wrap || !dateInput) return;

      const sync = () => {
        const isTestDrive = select.value === "test_drive";
        wrap.classList.toggle("hidden", !isTestDrive);
        dateInput.required = isTestDrive;
      };

      select.addEventListener("change", sync);
      sync();
    });
  }

  /* ---------- Reveal sections as they enter the viewport ---------- */
  function initReveal() {
    const elements = Array.from(document.querySelectorAll(".reveal"));
    if (!elements.length) return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion || !("IntersectionObserver" in window)) {
      elements.forEach((element) => element.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -32px 0px" }
    );

    elements.forEach((element) => observer.observe(element));

    // Safety net: never leave content hidden if the observer is throttled,
    // the page is printed, or a section is jumped over via an anchor link.
    window.setTimeout(() => {
      elements.forEach((element) => element.classList.add("is-visible"));
      observer.disconnect();
    }, 900);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
