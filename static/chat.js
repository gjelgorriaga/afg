"use strict";
(() => {
  const chat = $("#assistant"), launch = $("#ask"), log = $("#thread");
  const form = $("#ask-form"), input = form.querySelector("input");
  const send = form.querySelector("button"), reset = $("#reset-thread");
  const status = $("#chat-status"), counter = $("#chat-count");
  let context, last, pending = false;

  let generation=0;
  document.addEventListener("afg-session-end",()=>{
    generation++;
    if(chat.matches(":popover-open")) chat.hidePopover();
    log.replaceChildren();
    input.value="";
    updateComposer();
  });
  function mount() {
    const frame = panel.querySelector(".detail-frame");
    const parent = dialog.open ? dialog : document.body;
    if (launch.parentElement !== parent) parent.append(launch, chat);
    context = dialog.open && frame ? Number(frame.dataset.product) : null;
  }
  new MutationObserver(mount).observe(panel, {childList:true});
  dialog.addEventListener("close", mount);
  mount();

  function updateComposer() {
    const left = input.maxLength - input.value.length;
    counter.textContent = left <= 30 ? String(left) : "";
    counter.setAttribute("aria-label", left + " caracteres disponibles");
    send.disabled = pending || !input.value.trim();
    reset.disabled = pending;
    status.textContent = pending ? "Consultando el catálogo…" : "";
  }
  function append(node) {
    log.append(node);
    while (log.childElementCount > 45) log.firstChild.remove();
  }
  function say(message, mine = false) {
    append(el("p",mine ? "mine" : "",message));
    log.scrollTop = log.scrollHeight;
  }
  function suggest(label, action = () => answer(label)) {
    const choice=btn(label,action);
    append(choice);
    return choice;
  }
  function openInfo(id) {
    if (!dialog.open) dialog.addEventListener("close",()=>{
      if (!dialog.open) { mount(); launch.focus({preventScroll:true}); }
    },{once:true});
    chat.hidePopover();
    launch.focus({preventScroll:true});
    document.querySelector('footer [data-info="'+id+'"]').click();
  }
  function start() {
    last = context;
    log.replaceChildren();
    input.value = "";
    updateComposer();
    say(context ? "¿Qué querés saber de " + $("#panelTitle").textContent + "?" :
      "¡Hola! Soy el asistente automático de AFG. Puedo buscar productos, precios y stock.");
    if (context) suggest("Precio y stock");
    else suggest("Ver categorías");
    suggest("Cómo comprar");
    suggest("Mis pedidos");
    if (!context) {
      for (const button of document.querySelectorAll("footer [data-info]")) {
        suggest(button.textContent.trim(), () => openInfo(button.dataset.info));
      }
    }
    log.scrollTop = 0;
  }
  reset.onclick = () => { start(); input.focus(); };
  input.oninput = updateComposer;
  chat.addEventListener("beforetoggle", event => {
    if (event.newState !== "open") return;
    if (context !== last || !log.childElementCount) start();
    requestAnimationFrame(() => {if (chat.matches(":popover-open")) input.focus({preventScroll:true})});
  });

  const words = text => normalize(text).match(/[a-z0-9]+/g) || [];
  const stem = w => w.replace(/(n|r|l)es$/, "$1").replace(/s$/, "");
  function resultsPage(products, offset = 0) {
    const end = Math.min(products.length, offset + 5);
    const first = el("p", "result-summary", products.length > 5
      ? "Productos " + (offset + 1) + " a " + end + " de " + products.length
      : "Disponibilidad al consultar");
    append(first);
    for (const p of products.slice(offset,end)) {
      const result=suggest(p.name+" · "+money(p.price)+" · "+stockLabel(p),async()=>{
        if (pending) return;
        const ok=await refreshCatalog();
        if (!ok || !result.isConnected || !chat.matches(":popover-open")) return;
        const product = state.products.find(item=>item.id===p.id);
        if (!product) {
          result.disabled=true;
          result.replaceChildren(el("strong","",p.name),el("span","","Retirado del catálogo"));
          return say("Este artículo ya no está publicado.");
        }
        if (product.price!==p.price || product.stock!==p.stock || product.name!==p.name) {
          result.disabled=true;
          say("Cambió la información. Revisá el nuevo precio y la disponibilidad.");
          resultsPage([product]);
          return;
        }
        chat.hidePopover();
        detail(product);
      });
      result.className="chat-product";
      const title=el("strong","",p.name);
      result.replaceChildren(title,el("span","", "· "+money(p.price)+" · "+stockLabel(p)));
    }
    if (end < products.length) {
      suggest("Mostrar más", event => {
        event.currentTarget.remove();
        resultsPage(products,end);
      });
    }
    // Mantener a la vista el primer resultado incluso en ventanas bajas.
    log.scrollTop += first.getBoundingClientRect().top-log.getBoundingClientRect().top-10;
  }
  async function refreshCatalog(retry) {
    pending=true;
    updateComposer();
    const id=context;
    const version=generation;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),8000);
    try {
      const response=await fetch("/api/catalog",{cache:"no-store",credentials:"omit",signal:controller.signal});
      if (!response.ok) throw new Error();
      const data=await response.json();
      if (!Array.isArray(data.products)) throw new Error();
      if (version!==generation || context!==id || !chat.matches(":popover-open")) return false;
      state.products=data.products;
      render();
      return true;
    } catch {
      if (version===generation && context===id && chat.matches(":popover-open")) {
        say("No pude verificar el stock. Volvé a consultar en un momento.");
        if(retry) suggest("Reintentar consulta",e=>{
          if (pending) return;
          e.currentTarget.remove();
          retry();
        });
        log.scrollTop=log.scrollHeight;
      }
      return false;
    } finally {
      clearTimeout(timer);
      pending=false;
      updateComposer();
    }
  }
  async function answer(text,category=null) {
    if (pending || !text.trim()) return;
    let q = normalize(text);
    if(!category && (/@|(?:\d[ -]?){12,}|\b(?:mi clave|mi contrasena|codigo de acceso)\b/.test(q))) {
      return say("Por privacidad, evitá escribir correos, claves o datos de tarjeta. Consultá por producto o categoría.");
    }
    say(text,true);
    if(!category && /\d/.test(q) && /\b(usd|dolares?|eur|euros?)\b|u\$s|us\$/.test(q))
      return say("Solo filtro en pesos uruguayos. Indicá el presupuesto en UYU, sin conversión automática.");
    if(!category && /\b(hasta|menos de|maximo)\b/.test(q) &&
       !/\b(hasta|menos de|maximo)\s*\$?\s*(?:[1-9]\d{0,2}(?:\.\d{3})+|[1-9]\d{0,7})(?![\d.,]\d|\w)/.test(q))
      return say("Usá un monto entero en pesos, por ejemplo hasta $ 1.500.");
    if (!category) {
    if (/preguntas frecuentes|\bfaq\b|^ayuda\b/.test(q)) return openInfo("faq");
    if (/sobre nosotros|quienes son|historia de afg/.test(q)) return openInfo("about");
    if (/cancel/.test(q) && /pedido|reserva/.test(q)) {
      say("En Mis pedidos, elegí Cancelar reserva mientras siga activa.");
      suggest("Abrir mis pedidos", () => {chat.hidePopover(); actions.orders()});
      return;
    }
    if (/moneda|en que pesos|\buyu\b|\bdolares\b/.test(q) && !/\d/.test(q))
      return say("Los precios están expresados en pesos uruguayos (UYU).");
    if (/favorit/.test(q))
      return say("Tocá el corazón de un producto para guardarlo. Tus favoritos quedan en este navegador.");
    if (/pedido|seguimiento|historial/.test(q)) {
      say("En Mis pedidos podés revisar tus compras con tu cuenta.");
      suggest("Abrir mis pedidos", () => {chat.hidePopover(); actions.orders()});
      return;
    }
    if (/asesor|interiorismo|arquitecta/.test(q)) {
      say("Contanos qué ambiente querés mejorar, tu presupuesto en pesos y adjuntá hasta cuatro fotos opcionales.");
      suggest("Abrir asesoramiento",()=>{chat.hidePopover();api("state",null,studio)});return;
    }
    if (/envio|entrega|retiro|dac\b/.test(q))
      return say("Después del pago simulado elegí retiro en el local o envío por DAC en Mis pedidos. Flete a confirmar. No se generan despachos reales.");
    if (/devolucion/.test(q)) return say("No tengo condiciones de devolución confirmadas para esta tienda de prueba.");
    if (/comprar|reserva|pagar|pago|tarjeta/.test(q))
      return say("Agregá el producto al carrito e ingresá a tu cuenta. Al agregar al carrito se aparta stock durante 15 minutos. Al confirmar tenés otros 15 minutos para pagar. El pago es simulado. No ingreses datos de tarjeta.");
    if (/^(hola|buenas)[!. ]*$/.test(q))
      return say("¡Hola! Decime qué producto buscás y te paso el precio y la disponibilidad.");
    }
    const id = context;
    if (!await refreshCatalog(()=>answer(text,category))) return;
    {
      const list = state.products;
      const current = list.find(p=>p.id===id);
      if (id) {
        const badge = panel.querySelector(".photo-stock");
        if (!badge) return;
        badge.textContent = current ? stockLabel(current) : "No disponible";
        badge.classList.toggle("sold", !current?.stock);
        panel.querySelector(".hint").textContent = current ? current.category+" · "+stockLabel(current) : "No disponible";
        const buy = panel.querySelector(".cta");
        buy.disabled = !current || (!current.stock && !quantity(current.id));
        const price=panel.querySelector(":scope > strong");
        if(price) price.textContent=current ? money(current.price) : "Artículo retirado";
        if (!current || (!current.stock && !quantity(current.id))) buy.textContent = current ? "Agotado" : "No disponible";
        else {
          buy.textContent = atLimit(current) ? "Ver carrito" : "Agregar al carrito";
          panel.querySelector("strong").textContent = money(current.price);
        }
      }
      if(category) {
        const items=list.filter(p=>p.category===category);
        if(!items.length) return say("Ya no quedan artículos publicados en esa categoría.");
        return resultsPage(items);
      }
      if (/categorias|catalogo|que venden/.test(q)) {
        say("Elegí una categoría para ver precios y existencias.");
        for (const c of new Set(list.map(p=>p.category))) suggest(c,()=>answer(c,c)).className="chat-category";
        log.scrollTop=log.scrollHeight;
        return;
      }
      const budget = q.match(/\b(hasta|menos de|maximo)\s*\$?\s*(\d+(?:\.\d{3})*)\s*(?:pesos|uyu)?\b/);
      if (budget) q = q.replace(budget[0],"");
      const available = /\b(con stock|en stock|disponibles)\b/.test(q);
      q = q.replace(/\b(con stock|en stock|disponibles)\b/g,"");
      const tokens = words(q).filter(w=>w.length>1 && !/^(el|la|los|las|de|en|un|una|del|con|que|hay|tienen|tenes|cuanto|cuantos|cuantas|cuesta|sale|quedan|precio|stock|disponible|disponibles|quiero|ver|busco|me|podes|decir|por|favor|este|esta|producto|productos|del|al|hola|mostrame|mostrar|necesito)$/.test(w)).map(stem);
      let results = tokens.length ? list.filter(p=>{
        const tags = words(p.name+" "+p.category).map(stem);
        return tokens.every(t=>tags.includes(t));
      }) : current ? [current] : budget || available ? list : [];
      if (budget) {
        const top = Number(budget[2].replaceAll(".",""));
        results = results.filter(p=>budget[1]==="menos de" ? p.price<top : p.price<=top);
      }
      if (available) results = results.filter(p=>p.stock>0);
      if (!results.length) {
        say(id && !current && !tokens.length ? "Este artículo ya no está publicado." :
          "Probá con el nombre o la categoría, por ejemplo «jarrones».");
        suggest("Ver categorías");
        return;
      }
      resultsPage(results);
    }
  }
  form.onsubmit = e => {
    e.preventDefault();
    if (pending || !input.value.trim()) return;
    const value = input.value.trim();
    input.value = "";
    updateComposer();
    answer(value);
    input.focus();
  };
})();
