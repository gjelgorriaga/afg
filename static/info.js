"use strict";
(() => {
  function prepareFaq(section, fromStory) {
    const search = section.querySelector("#faq-search");
    const entries = [...section.querySelectorAll("details")];
    const count = section.querySelector("#faq-count");
    const empty = section.querySelector("#faq-empty");
    const expand = section.querySelector("#faq-expand");
    const visible = () => entries.filter(item => !item.hidden);
    function caption() {
      expand.textContent = visible().every(item => item.open) ? "Contraer todas" : "Expandir todas";
    }
    function filterFaq() {
      const terms = normalize(search.value).trim().split(/\s+/);
      for (const item of entries) {
        const text = normalize(item.textContent);
        item.hidden = !terms.every(term => text.includes(term));
        if (item.hidden) item.open = false;
      }
      const n = visible().length;
      count.textContent = n === 1 ? "1 pregunta" : n + " preguntas";
      empty.hidden = n > 0;
      expand.hidden = n === 0;
      caption();
    }
    search.addEventListener("input", filterFaq);
    empty.querySelector("button").onclick = () => {
      search.value = "";
      filterFaq();
      search.focus();
    };
    for (const entry of entries) entry.addEventListener("toggle", caption);
    expand.onclick = () => {
      const open = !visible().every(item => item.open);
      for (const item of visible()) item.open = open;
      caption();
    };
    if (fromStory) {
      section.prepend(btn("← Volver a Sobre nosotros", () => {
        document.querySelector('footer [data-info="about"]').click();
        panel.querySelector('.story [data-info="faq"]').focus();
      }, "faq-back"));
    }
    filterFaq();
  }
  document.addEventListener("click", event => {
    const button = event.target.closest("button[data-info]");
    if (!button) return;
    const template = document.getElementById(button.dataset.info);
    if (!(template instanceof HTMLTemplateElement)) return;
    const section = template.content.firstElementChild.cloneNode(true);
    if (section.matches(".faq")) prepareFaq(section, Boolean(button.closest(".story")));
    show(button.textContent.trim(), section);
  });
})();
