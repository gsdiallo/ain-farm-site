/* AIN Farm — interactions légères, sans bibliothèque externe. */
(function () {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  /* En-tête collant */
  const header = $("#site-header");
  const onScroll = () => header && header.classList.toggle("is-scrolled", window.scrollY > 12);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* Menu mobile */
  const toggle = $(".menu-toggle");
  const mobileNav = $("#mobile-nav");
  if (toggle && mobileNav) {
    const setMenu = (open) => {
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu");
      mobileNav.hidden = !open;
      document.body.classList.toggle("nav-open", open);
    };
    toggle.addEventListener("click", () => setMenu(toggle.getAttribute("aria-expanded") !== "true"));
    $$("a", mobileNav).forEach((link) => link.addEventListener("click", () => setMenu(false)));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        setMenu(false);
        toggle.focus();
      }
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 1080) setMenu(false);
    });
  }

  /* Apparition douce au défilement */
  const revealItems = $$("[data-reveal]");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  } else {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -36px" });
    revealItems.forEach((item) => observer.observe(item));
  }

  /* Notifications */
  $$("[data-toast]").forEach((toast) => {
    const dismiss = () => {
      toast.classList.add("is-leaving");
      window.setTimeout(() => toast.remove(), 260);
    };
    const close = $("[data-toast-close]", toast);
    if (close) close.addEventListener("click", dismiss);
    window.setTimeout(dismiss, toast.classList.contains("toast--error") ? 10000 : 6500);
  });

  /* Sélecteurs de quantité */
  const formatQty = (value, decimals) => {
    const rounded = Math.round(value * 1000) / 1000;
    // Les champs type="number" attendent toujours le point décimal, même en français.
    return decimals ? String(rounded) : String(Math.round(rounded));
  };
  const normalizeQty = (value) => Number(String(value).replace(",", ".")) || 0;

  $$("[data-qty]").forEach((wrapper) => {
    const input = $("input", wrapper);
    if (!input) return;
    const step = parseFloat(wrapper.dataset.step || input.step || "1") || 1;
    const min = parseFloat(input.min || String(step)) || step;
    const max = input.max ? parseFloat(input.max) : null;
    const decimals = input.dataset.decimals === "0" ? 0 : (String(step).includes(".") ? 1 : 0);
    const clamp = (value) => {
      let result = Math.max(min, value);
      if (max !== null && !Number.isNaN(max)) result = Math.min(max, result);
      return result;
    };
    $$("[data-qty-btn]", wrapper).forEach((button) => {
      button.addEventListener("click", () => {
        const delta = button.dataset.qtyBtn === "minus" ? -step : step;
        const raw = normalizeQty(input.value) || min;
        const next = clamp(Math.round((raw + delta) * 1000) / 1000);
        input.value = formatQty(next, decimals);
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
    input.addEventListener("blur", () => {
      const current = normalizeQty(input.value);
      const base = Number.isFinite(current) && current > 0 ? current : min;
      const next = clamp(Math.ceil((base - min) / step) * step + min);
      input.value = formatQty(next, decimals);
    });
  });

  /* Filtres du catalogue */
  $$("[data-filter-select]").forEach((select) => {
    select.addEventListener("change", () => select.form && select.form.submit());
  });

  /* Copier dans le presse-papiers */
  $$("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
      const value = button.dataset.copy || "";
      try {
        await navigator.clipboard.writeText(value);
      } catch (error) {
        const input = document.createElement("textarea");
        input.value = value;
        input.style.position = "fixed";
        input.style.opacity = "0";
        document.body.appendChild(input);
        input.select();
        document.execCommand("copy");
        input.remove();
      }
      const previousHtml = button.innerHTML;
      const previousLabel = button.getAttribute("aria-label");
      const isTextButton = button.classList.contains("copy-button--text");
      const label = button.dataset.copyLabel || (isTextButton ? "Copié !" : "");
      if (label) button.textContent = label;
      else button.setAttribute("aria-label", "Copié !");
      button.classList.add("is-copied");
      window.setTimeout(() => {
        if (label) button.innerHTML = previousHtml;
        else if (previousLabel) button.setAttribute("aria-label", previousLabel);
        button.classList.remove("is-copied");
      }, 2200);
    });
  });

  /* Tunnel de commande : afficher la zone uniquement pour la livraison */
  const syncFulfillment = () => {
    const selected = $('input[name="fulfillment"]:checked');
    if (!selected) return;
    $$("[data-fulfillment-field]").forEach((field) => {
      const shouldShow = field.dataset.fulfillmentField === selected.value;
      field.hidden = !shouldShow;
      $$("select, input", field).forEach((control) => {
        control.disabled = !shouldShow;
      });
    });
  };
  if ($('input[name="fulfillment"]')) {
    $$('input[name="fulfillment"]').forEach((input) => input.addEventListener("change", syncFulfillment));
    syncFulfillment();
  }

  /* Formset dynamique des demandes de devis */
  $$("[data-formset]").forEach((formset) => {
    const prefix = formset.dataset.formsetPrefix || formset.dataset.formset || "items";
    const rows = $("[data-formset-rows]", formset);
    const template = $("template[data-formset-template]", formset);
    const addButton = $("[data-formset-add]", formset);
    const emptyState = $("[data-formset-empty]", formset);
    const totalInput = formset.querySelector(`input[name="${prefix}-TOTAL_FORMS"]`);
    if (!rows || !template || !totalInput) return;

    const visibleRows = () => $$("[data-formset-row]", rows).filter((row) => !row.classList.contains("is-removed"));
    const refresh = () => {
      if (emptyState) emptyState.hidden = visibleRows().length > 0;
    };
    const markRemoved = (row) => {
      const checkbox = row.querySelector('input[type="checkbox"][name$="-DELETE"]');
      if (checkbox) checkbox.checked = true;
      row.classList.add("is-removed");
      row.hidden = true;
      refresh();
    };
    formset.addEventListener("click", (event) => {
      const removeButton = event.target.closest("[data-formset-remove]");
      if (!removeButton) return;
      const row = removeButton.closest("[data-formset-row]");
      if (row) markRemoved(row);
    });
    if (addButton) {
      addButton.addEventListener("click", () => {
        const index = parseInt(totalInput.value, 10) || 0;
        const markup = template.innerHTML.replace(/__prefix__/g, String(index));
        const holder = document.createElement("div");
        holder.innerHTML = markup.trim();
        const newRow = holder.firstElementChild;
        if (!newRow) return;
        rows.appendChild(newRow);
        totalInput.value = String(index + 1);
        refresh();
        const firstField = newRow.querySelector("select, input:not([type=hidden])");
        if (firstField) firstField.focus();
      });
    }
    refresh();
  });

  /* Calendrier des saisons : onglets accessibles, sans dépendance externe */
  $$("[data-season-calendar]").forEach((calendar) => {
    const tabs = $$("[data-season-tab]", calendar);
    const panels = $$("[data-season-panel]", calendar);
    if (!tabs.length || !panels.length) return;
    const activate = (month, moveFocus) => {
      tabs.forEach((tab) => {
        const active = tab.dataset.seasonTab === month;
        tab.classList.toggle("is-active", active);
        tab.setAttribute("aria-selected", String(active));
        tab.tabIndex = active ? 0 : -1;
        if (active && moveFocus) tab.focus();
      });
      panels.forEach((panel) => {
        const active = panel.dataset.seasonPanel === month;
        panel.classList.toggle("is-active", active);
        panel.hidden = !active;
      });
      calendar.dataset.season = month;
    };
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => activate(tab.dataset.seasonTab, false));
      tab.addEventListener("keydown", (event) => {
        const index = tabs.indexOf(tab);
        let next = null;
        if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = tabs.length - 1;
        if (next === null) return;
        event.preventDefault();
        activate(tabs[next].dataset.seasonTab, true);
      });
    });
    const initial = tabs.find((tab) => tab.getAttribute("aria-selected") === "true") || tabs[0];
    activate(initial.dataset.seasonTab, false);
  });

  /* Confirmation des actions sensibles (annulation, suppression) */
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const message = form.dataset.confirm;
    if (message && !window.confirm(message)) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  }, true);

  /* Éviter les doubles envois */
  $$("form[data-loading-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const buttons = $$('button[type="submit"]', form);
      buttons.forEach((button) => {
        button.disabled = true;
        button.classList.add("is-loading");
      });
    });
  });
})();
