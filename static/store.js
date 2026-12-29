"use strict";
const $ = (selector) => document.querySelector(selector);
const dialog = $("dialog"),
  panel = $("#panel"),
  grid = $("#grid");
let state = { products: [], cart: [], orders: [] },
  category = "",
  query = "",
  busy = false,
  tick;
let favorites = new Set();
try {
  favorites = new Set(
    JSON.parse(localStorage.getItem("afg-favorites") || "[]"),
  );
} catch {}
const icons = {
  menu: "M3 6h18M3 12h18M3 18h18",
  instagram: "M7 3h10a4 4 0 0 1 4 4v10a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V7a4 4 0 0 1 4-4Z M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z M17.5 6.5h.1",
  whatsapp: "M21 11.5a9 9 0 0 1-13 8L3 21l1.5-5A9 9 0 1 1 21 11.5Z M8 7l2 3-1 1c1 2 2 3 4 4l1-1 3 2c-1 4-10 0-10-7Z",
  down: "M5 9l7 7 7-7",
  search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5",
  user: "M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21a8 7 0 0 1 16 0",
  heart: "M12 21L3.6 12.6C-1 7.4 6.3.1 12 6.1 17.7.1 25 7.4 20.4 12.6Z",
  packed: "M4 7h16l1 14H3ZM8 9V6a4 4 0 0 1 8 0v3M8.5 14l2.5 2.5 5-5",
  bag: "M4 7h16l1 14H3ZM8 9V6a4 4 0 0 1 8 0v3",
  forward: "M3 12h18M14 5l7 7-7 7",
  sort: "M3 6h18M6 12h12M9 18h6",
  close: "M5 5l14 14M19 5L5 19",
  plus: "M12 4v16M4 12h16",
};
function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg"),
    path = document.createElementNS(ns, "path");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("viewBox", "0 0 24 24");
  path.setAttribute("d", icons[name]);
  svg.append(path);
  return svg;
}
document
  .querySelectorAll("[data-icon]")
  .forEach((i) => i.append(icon(i.dataset.icon)));
function el(tag, cls = "", text = "") {
  const n = document.createElement(tag);
  n.className = cls;
  n.textContent = text;
  return n;
}
function btn(text, action, cls = "", label = "") {
  const b = el("button", cls, text);
  b.type = "button";
  b.addEventListener("click", action);
  if (label) b.setAttribute("aria-label", label);
  return b;
}
const money = (n) => "$ " + n.toLocaleString("es-UY");
const hint = (t) => el("p", "hint", t);
const storeTitle = document.title;
const productURL = id => "/?producto=" + id;
let originPanel = null;
function leaveProduct() {
  originPanel = null;
  if (!document.querySelector("dialog .detail")) return;
  document.title = storeTitle;
  if (new URLSearchParams(location.search).has("producto")) {
    if (history.state?.openedFromShop) history.back();
    else history.replaceState(null, "", "/");
  }
}
function restoreProduct() {
  const id = new URLSearchParams(location.search).get("producto");
  const product = state.products.find(p => String(p.id) === id);
  if (product) {
    if (history.state?.openedFromShop) {
      const ctx=history.state;
      if (ctx.category !== category || ctx.query !== query || ctx.sort !== $("#sort").value) {
        category=ctx.category || "";
        query=ctx.query || "";
        $("#sort").value=ctx.sort || "all";
        render();
      }
      originPanel = ctx.source || null;
    }
    detail(product, false);
  } else {
    document.title = storeTitle;
    if (dialog.open && panel.querySelector(".detail")) {
      const previous = originPanel;
      if (previous && id === null) {
        if (previous.name==="Buscar") search(previous);
        else if (previous.name==="Favoritos") saved();
        else cart();
        dialog.scrollTop=previous.offset;
        panel.querySelector('[data-view="'+previous.id+'"]')?.focus({preventScroll:true});
      } else dialog.close();
    }
    if (id !== null) {
      history.replaceState(null, "", "/#coleccion");
      $("#missing-product")?.remove();
      const notice = el("div", "client-note");
      notice.id = "missing-product";
      notice.setAttribute("role", "status");
      notice.append(el("span", "", "Este producto ya no está disponible. Podés explorar el resto de la colección."),
        btn("Cerrar aviso", () => {
          notice.remove();
          $("#coleccion").focus({preventScroll:true});
        }, "text"));
      $("#coleccion").prepend(notice);
      $("#coleccion").scrollIntoView();
    }
  }
}
function show(title, ...nodes) {
  if (!nodes.some(n => n.classList.contains("detail-frame"))) leaveProduct();
  clearInterval(tick);
  $("#panelTitle").textContent = title;
  panel.replaceChildren(...nodes);
  $("#error").textContent = "";
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  $("#close").focus();
}
$("#close").onclick = () => dialog.close();
dialog.onclose = () => {
  if (!dialog.open) {
    clearInterval(tick);
    leaveProduct();
    panel.replaceChildren();
  }
};
dialog.onclick = (e) => {
  if (e.target === dialog && e.clientX < dialog.getBoundingClientRect().left)
    dialog.close();
};
function failure(message) {
  if (!dialog.open)
    show(
      "No pudimos continuar",
      btn("Actualizar la tienda", () => location.reload(), "cta"),
    );
  $("#error").textContent = message;
}
// Una señal entre pestañas nunca autoriza operaciones ni contiene datos de la cuenta.
const sessionEvents = typeof BroadcastChannel === "function"
  ? new BroadcastChannel("afg-customer-session") : null;
let sessionVersion = 0;
function resetSession(message) {
  sessionVersion++;
  document.dispatchEvent(new Event("afg-session-end"));
  state = {user:null, products:state.products, cart:[], orders:[]};
  render();
  const notice = el("p", "session-notice", message);
  notice.setAttribute("role", "alert");
  show("Sesión finalizada", notice,
    btn("Actualizar la tienda", () => location.reload(), "cta"));
}
if (sessionEvents) sessionEvents.onmessage = event => {
  if (event.data === "logout" && state.user)
    resetSession("Cerraste sesión en otra pestaña. Actualizá para seguir usando la tienda.");
};
async function api(path, body, done, onError = failure) {
  if (busy) return;
  const version = sessionVersion;
  busy = true;
  $("#error").textContent = "";
  try {
    const res = await fetch(
      "/api/" + path,
      body instanceof FormData ? {
        method:"POST", headers:{"X-CSRF-Token":state.csrf}, body
      } : body
        ? {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRF-Token": state.csrf,
            },
            body: JSON.stringify(body),
          }
        : { cache: "no-store" },
    );
    const result = await res.json();
    if (sessionVersion !== version) return;
    if (!res.ok) {
      if (res.status === 403 && result.error?.startsWith("Sesión vencida")) {
        resetSession("Tu sesión venció. Actualizá la tienda antes de continuar. No repetimos la operación.");
        return;
      }
      onError(result.error || "Actualizá la página e intentá de nuevo.", res.status);
      return;
    }
    state = result;
    state.products = state.products.filter((p) => p.active !== false);
    render();
    if (path === "logout") {
      document.dispatchEvent(new Event("afg-session-end"));
      sessionEvents?.postMessage("logout");
    }
    if (done) done();
  } catch {
    if (sessionVersion !== version) return;
    onError(
      "No se pudo actualizar la tienda. Revisá tu conexión y recargá la página.",
    );
  } finally {
    busy = false;
  }
}
function photo(p, cls = "") {
  const img = el("img", cls);
  img.alt = p.name;
  img.loading = cls ? "eager" : "lazy";
  function placeholder() {
    img.onerror = null;
    img.alt = p.name + " · sin foto";
    img.src = "/static/photos/pendiente.svg";
  }
  img.onerror = placeholder;
  if (typeof p.image === "string" && /^\/media\/[a-zA-Z0-9_-]+$/.test(p.image)) img.src = p.image;
  else if (p.id <= 20 && !p.image) img.src = "/static/photos/" + p.id + ".webp";
  else placeholder();
  return img;
}
function stockLabel(p) {
  if (!p.stock) return "Agotado";
  return p.stock === 1 ? "1 disponible" : p.stock.toLocaleString("es-UY") + " disponibles";
}
function productPhoto(p, isDetail = false) {
  const frame = el("span", isDetail ? "detail-frame" : "photo");
  frame.dataset.product = p.id;
  frame.append(
    photo(p, isDetail ? "detail" : ""),
    el("span", p.stock ? "photo-stock" : "photo-stock sold", stockLabel(p)),
  );
  if (isDetail) {
    const image = frame.querySelector("img");
    const zoom = btn("", () => {
      const enlarged = frame.classList.toggle("enlarged");
      zoom.setAttribute("aria-pressed", enlarged);
      zoom.title = enlarged ? "Restablecer foto" : "Ampliar foto";
      zoom.replaceChildren(icon(enlarged ? "close" : "search"));
    }, "zoom-photo", "Ampliar foto");
    zoom.title = "Ampliar foto";
    zoom.setAttribute("aria-pressed", "false");
    zoom.append(icon("search"));
    zoom.hidden = image.src.endsWith("/pendiente.svg");
    image.addEventListener("error", () => { zoom.hidden = true });
    frame.append(zoom);
  }
  return frame;
}
function toggle(p) {
  if (favorites.has(p.id)) favorites.delete(p.id);
  else favorites.add(p.id);
  try {
    localStorage.setItem("afg-favorites", JSON.stringify([...favorites]));
  } catch {}
  const heart = grid.querySelector('[data-favorite="' + p.id + '"]');
  if (heart) heart.setAttribute("aria-pressed", favorites.has(p.id));
}
const quantity = (id) =>
  state.cart.find((c) => c.product_id === id)?.quantity || 0;
function change(id, q) {
  api("cart", { product_id: id, quantity: q }, cart);
}
function changeQuantity(id, q, action) {
  const offset = dialog.scrollTop;
  api("cart", { product_id: id, quantity: q }, () => {
    if (!dialog.open || $("#panelTitle").textContent !== "Tu carrito") return;
    cart();
    dialog.scrollTop = offset;
    const controls = panel.querySelector('[data-quantity="' + id + '"]');
    if (!controls) return;
    const target = controls.querySelector("." + action + ":enabled") ||
      controls.querySelector("button:enabled");
    target?.focus({ preventScroll: true });
  });
}
const atLimit = p => quantity(p.id) > 0 && (p.stock === 0 || quantity(p.id) >= 99);
function add(p) {
  if (atLimit(p)) return api("state", null, cart);
  change(p.id, quantity(p.id) + 1);
}
function quickAdd(p) {
  const button = btn("", () => add(p), "add", "Agregar al carrito · " + p.name);
  if (atLimit(p)) {
    button.classList.add("packed");
    button.setAttribute("aria-label", "Ver carrito · " + p.name + " · límite alcanzado");
    button.title="Ver carrito";
  } else {
    const units = quantity(p.id);
    button.title = units ? "Agregar otra unidad · " + units + " en el carrito" : "Agregar al carrito";
    if (units) button.setAttribute("aria-label", p.name + " · " + button.title);
  }
  button.append(icon(atLimit(p) ? "packed" : "plus"));
  return button;
}
function card(p) {
  const article = el("article"),
    link = el("a", "item");
  link.href = productURL(p.id);
  link.setAttribute("aria-label", [p.name, money(p.price) + " UYU", stockLabel(p)].join(" · "));
  link.addEventListener("click", e => {
    if (e.button || e.ctrlKey || e.shiftKey || e.altKey || e.metaKey) return;
    e.preventDefault();
    detail(p);
  });
  const image = productPhoto(p);
  link.append(image, el("span", "cat", p.category), el("span", "name", p.name));
  const heart = btn("", () => toggle(p), "heart", "Favorito · " + p.name);
  heart.setAttribute("aria-pressed", favorites.has(p.id));
  heart.dataset.favorite = p.id;
  heart.append(icon("heart"));
  const price = el("div", "priceLine");
  price.append(el("span", "", money(p.price)));
  if (p.stock > 0 || quantity(p.id)) price.append(quickAdd(p));
  article.append(link, heart, price);
  return article;
}
const normalize = (s) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
function matchingProducts(query, category = "") {
  const term=normalize(query);
  return state.products.filter(
    (p) =>
      p.active !== false &&
      (!category || p.category === category) &&
      (!term || normalize([p.name,p.category,p.description].join(" ")).includes(term)),
  );
}
function categories() {
  return ["", ...new Set(state.products.map((p) => p.category))].map((c) => {
    const b = btn(c || "Todo", () => filter(c, query), "pill");
    b.setAttribute("aria-pressed", category === c);
    return b;
  });
}
function filter(c, s) {
  category = c;
  query = s;
  dialog.close();
  render();
  $("#coleccion").scrollIntoView();
  $("#categories [aria-pressed=true]")?.focus({ preventScroll: true });
  $("#categories [aria-pressed=true]")?.scrollIntoView({
    block: "nearest",
    inline: "nearest",
  });
}
let orderTimer;
function updateOrderLink() {
  clearTimeout(orderTimer);
  const button = $("#myOrders");
  button.hidden = state.user?.role !== "customer" || !state.orders.length;
  if (button.hidden) return;
  const active = state.orders.find(o=>o.status==="reserved" && o.expires_at*1000>Date.now());
  button.textContent = active ? "Reserva activa · Ver pedido →" : "Mis pedidos →";
  button.classList.toggle("has-reservation",Boolean(active));
  if(active) orderTimer = setTimeout(updateOrderLink, Math.max(1, active.expires_at*1000-Date.now()+50));
}
const names = new Intl.Collator("es-UY", { numeric: true, sensitivity: "base" });
let lastCatalog="", lastCategories="";
const roomLook=$("#room-look");
roomLook.onclick=()=>api("state",null,()=>search({room:"Living"}));
function render() {
  roomLook.hidden=!state.products.some(p=>p.stock>0 && /sofa|manta|almohadon|lampara|mesa auxiliar/.test(normalize(p.name)));
  updateOrderLink();
  if (category && !state.products.some(p => p.category === category)) category = "";
  const units = state.cart.reduce((sum, i) => sum + i.quantity, 0);
  const summary = units === 1 ? "1 unidad" : units + " unidades";
  $("#count").textContent = units > 99 ? "99+" : units;
  $("#mobile-count").textContent = units ? String(Math.min(units,99))+(units>99?"+":"") : "";
  if ($("#cart-count").textContent !== summary) $("#cart-count").textContent = summary;
  $('header [data-open="cart"]').title = "Carrito · " + summary;
  const categoryKey=JSON.stringify([category,...new Set(state.products.map(p=>p.category))]);
  if(categoryKey!==lastCategories) {
  lastCategories=categoryKey;
  const offset = $("#categories").scrollLeft;
  $("#categories").replaceChildren(...categories());
  $("#categories").scrollLeft = offset;
  }
  const key=JSON.stringify([category,query,$("#sort").value,state.products,state.cart,Array.from(favorites)]);
  if(key===lastCatalog && grid.firstElementChild && !grid.querySelector(".retry")) return;
  lastCatalog=key;
  $("#query").replaceChildren();
  if (query)
    $("#query").append(
      btn("Búsqueda “" + query + "” ×", () => filter(category, ""), "pill", "Quitar búsqueda “" + query + "”"),
    );
  const list = matchingProducts(query, category);

  const sorts = {
    low: (a, b) => a.price - b.price,
    high: (a, b) => b.price - a.price,
    az: (a, b) => names.compare(a.name, b.name),
    stock: (a, b) => Number(b.stock > 0) - Number(a.stock > 0),
  };
  const sort = sorts[$("#sort").value];
  if (sort) list.sort(sort);
  const count = list.length === 1 ? "1 producto" : list.length + " productos";
  $("#results-count").textContent = [count, category, query, $("#sort").selectedOptions[0]?.textContent]
    .filter(Boolean).join(" · ");
  const previous=new Map(Array.from(grid.children,node=>[node.dataset.key,node]));
  const next=list.map(p=>{
    const id=JSON.stringify([p,quantity(p.id),favorites.has(p.id)]);
    const entry=previous.get(String(p.id));
    if(entry && entry.cardVersion===id) return entry;
    const node=card(p);
    node.dataset.key=p.id;
    node.cardVersion=id;
    return node;
  });
  if(!list.length) grid.replaceChildren();
  else {
    const keep=new Set(next);
    for(const child of Array.from(grid.childNodes)) if(!keep.has(child)) child.remove();
    next.forEach((node,i)=>{if(grid.children[i]!==node) grid.insertBefore(node,grid.children[i]||null)});
  }
  $("#collectionEnd")?.remove();
  if (list.length>8) {
    const end=el("div","collection-end");
    end.id="collectionEnd";
    end.append(el("span","",(category || (query ? "Resultados" : "Todo"))+" · "+list.length+" productos"),
      btn("Volver a filtros ↑",()=>{
        const selected=$("#categories [aria-pressed=true]");
        selected?.focus({preventScroll:true});
        selected?.scrollIntoView({block:"center",inline:"nearest"});
      },"text"));
    grid.after(end);
  }
  if (!list.length) {
    const empty = el("div", "empty");
    empty.append(el("p", "", state.products.length
      ? "No encontramos productos con esos filtros."
      : "Estamos preparando la colección."));
    if (state.products.length)
      empty.append(btn("Ver toda la colección", () => filter("", ""), "cta"));
    if (query && state.products.length)
      empty.append(btn("Editar búsqueda", search, "text edit-search"));
    grid.append(empty);
  }
}
$("#sort").onchange = render;
function detail(p, navigate = true) {
  if (navigate && location.search !== "?producto=" + p.id) {
    const name = $("#panelTitle").textContent;
    originPanel = dialog.open && ["Favoritos","Tu carrito","Buscar"].includes(name)
      ? {name, offset:dialog.scrollTop, id:p.id, term:panel.querySelector("[name=q]")?.value,room:panel.querySelector(".search-preview")?.dataset.room} : null;
    history.pushState({openedFromShop:true,category,query,sort:$("#sort").value,source:originPanel}, "", productURL(p.id));
  }
  document.title = p.name + " · AFG Decoraciones";
  const buy = btn(
    atLimit(p) ? "Ver carrito" : p.stock ? "Agregar al carrito" : "Agotado",
    () => { const live = state.products.find(item => item.id === p.id); if (live && (live.stock || quantity(live.id))) add(live); },
    "cta",
  );
  buy.disabled = !p.stock && !quantity(p.id);
  const favorite = btn("", () => {
    toggle(p);
    updateFavorite();
  }, "text detail-favorite");
  function updateFavorite() {
    favorite.textContent = favorites.has(p.id) ? "Quitar de favoritos" : "Guardar en favoritos";
    favorite.setAttribute("aria-pressed", favorites.has(p.id));
  }
  favorite.addEventListener("sync-favorite",updateFavorite);
  updateFavorite();
  const specs = el("dl","specifications");
  for (const [name,value] of [["Medidas",p.dimensions],["Materiales",p.materials],["Cuidados",p.care]]) {
    if(value?.trim()) specs.append(el("dt","",name),el("dd","",value));
  }
  const delivery = el("details", "detail-delivery");
  delivery.append(
    el("summary", "", "Envíos y devoluciones"),
    el("p", "", "Tras el pago simulado podés elegir retiro en el local o envío por DAC. Flete a confirmar. No se realizan despachos, retiros ni devoluciones reales."),
  );
  show(
    p.name,
    productPhoto(p, true),
    hint(p.category + " · " + stockLabel(p)),
    el("strong", "", money(p.price)),
    ...(p.description?.trim() ? [el("p", "detail-description", p.description.trim())] : []),
    ...(atLimit(p) ? [hint("Ya agregaste la cantidad máxima disponible para este pedido.")] : []),
    buy,
    favorite,
    ...(specs.childElementCount ? [specs] : []),
    delivery,
  );
  if (!p.stock) {
    const alternatives = state.products.filter(item =>
      item.id !== p.id && item.active !== false && item.stock > 0 && item.category === p.category
    ).slice(0, 2);
    if (alternatives.length) {
      const choices = el("section", "detail-alternatives");
      choices.append(el("h3", "", "Disponibles en " + p.category));
      for (const item of alternatives) {
        const link = el("a", "alternative");
        link.href = productURL(item.id);
        const img = photo(item);
        img.alt = "";
        link.append(img, el("span", "", item.name), el("strong", "", money(item.price)));
        choices.append(link);
      }
      panel.append(choices);
    }
  }
  if (originPanel) panel.prepend(btn("← " + originPanel.name, () => history.back(), "text return-panel"));
}
function itemRow(p) {
  const row = el("div", "row"),
    info = el("div", "info");
  info.append(
    btn(p.name, () => detail(p)),
    hint(money(p.price)),
  );
  info.firstChild.dataset.view = p.id;
  row.append(photo(p,"row-photo"), info);
  return row;
}
function undoNotice(text, action) {
  const box=el("div","undo");
  const note=el("span","",text);
  note.setAttribute("role","status");
  box.append(note,btn("Deshacer",action,"text"));
  panel.prepend(box);
  box.lastChild.focus();
}
function saved() {
  const list=state.products.filter(p=>favorites.has(p.id));
  const amount=list.length===1 ? "1 favorito" : list.length+" favoritos";
  show("Favoritos", hint(amount+" · En este navegador"));
  for (const p of list) {
    const row = itemRow(p);
    row.querySelector(".info").append(el("span",p.stock?"saved-stock":"availability",stockLabel(p)));
    row.append(btn("Quitar", () => {
      toggle(p);
      saved();
      undoNotice("Quitaste "+p.name,()=>{
        if(!favorites.has(p.id)) toggle(p);
        saved();
        panel.querySelector('[data-view="'+p.id+'"]')?.focus();
      });
    },"text remove-saved","Quitar de favoritos · "+p.name));
    panel.append(row);
  }
  if (!list.length) panel.append(el("p","empty-saved","Marcá el corazón de un producto para guardarlo acá."));
  panel.append(btn("Ver colección", () => filter("", ""), "cta"));
}
window.addEventListener("storage", event=>{
  if(event.key!=="afg-favorites" && event.key!==null) return;
  try {
    const ids=JSON.parse(localStorage.getItem("afg-favorites")||"[]");
    if(!Array.isArray(ids)) return;
    favorites=new Set(ids.filter(Number.isInteger));
    document.querySelectorAll("[data-favorite]").forEach(b=>b.setAttribute("aria-pressed",favorites.has(Number(b.dataset.favorite))));
    panel.querySelector(".detail-favorite")?.dispatchEvent(new Event("sync-favorite"));
    if(dialog.open && $("#panelTitle").textContent==="Favoritos") saved();
  } catch { /* El almacenamiento local puede estar restringido. */ }
});
function removeLine(p,q) {
  api("cart",{product_id:p.id,quantity:0},()=>{
    if (!dialog.open || $("#panelTitle").textContent!=="Tu carrito") return;
    cart();
    const owner = state.user?.email;
    undoNotice("Quitaste "+q+" × "+p.name,async () => {
      const notice = panel.querySelector(".undo");
      let fresh = false;
      await api("state", null, () => { fresh = true });
      if (!fresh || !notice?.isConnected || !dialog.open) return;
      const item = state.products.find(product => product.id === p.id);
      if (state.user?.email !== owner || quantity(p.id) || !item || item.stock < q || item.price !== p.price) {
        cart();
        const note = el("div", "cart-update", "Cambió el carrito o la disponibilidad del producto. Conservamos la versión actual.");
        note.setAttribute("role", "alert");
        panel.prepend(note);
        return;
      }
      change(p.id,q);
    });
  });
}
function cart() {
  show("Tu carrito");
  let total = 0,
    invalid = false;
  for (const c of state.cart) {
    const p = state.products.find((p) => p.id === c.product_id),
      q = c.quantity;
    if (!p) {
      invalid = true;
      panel.append(
        btn(
          "Quitar artículo no disponible",
          () => change(c.product_id, 0),
          "text",
        ),
      );
      continue;
    }
    total += q * p.price;
    const row = itemRow(p),
      controls = el("div", "qty");
    controls.dataset.quantity = p.id;
    controls.setAttribute("role","group");
    controls.setAttribute("aria-label","Cantidad de "+p.name);
    if(q>1) {
      row.querySelector(".hint").textContent=money(p.price)+" c/u";
      row.lastChild.append(el("strong","line-total",money(q*p.price)));
    }
    const plus = btn("+", () => changeQuantity(p.id, q + 1, "increase"), "increase", "Sumar una unidad");
    plus.disabled = q >= 99 || p.stock === 0;
    controls.append(
      btn("−", () => q===1 ? removeLine(p,q) : changeQuantity(p.id, q - 1, "decrease"), "decrease", "Restar una unidad"),
      el("span", "", q),
      plus,
      btn("Quitar", () => removeLine(p,q), "text"),
    );
    row.lastChild.append(controls);
    if (plus.disabled)
      row.lastChild.append(el("small","qty-bound",q===99 ? "Máximo por pedido" : "Todo el stock disponible en tu carrito"));
    panel.append(row);
  }
  if (!state.cart.length) {
    panel.append(
      el("p", "", "Tu carrito está vacío."),
      btn("Ver colección", () => filter("", ""), "cta"),
    );
    const suggestions = state.products
      .filter(p => p.active !== false && p.stock > 0)
      .sort((a,b) => Number(favorites.has(b.id)) - Number(favorites.has(a.id)))
      .slice(0, 2);
    if (suggestions.length && state.user?.role !== "admin") {
      const section = el("section", "suggestions");
      section.append(el("h3", "", "Para empezar"));
      for (const product of suggestions) {
        const row = itemRow(product);
        row.append(quickAdd(product));
        section.append(row);
      }
      panel.append(section);
    }
    return;
  }
  const units=state.cart.reduce((n,x)=>n+x.quantity,0);
  panel.prepend(el("div","cart-count",units===1?"1 unidad":units+" unidades"));
  const expiration = Math.min(...state.cart.map(c=>c.expires_at));
  const countdown = el("p","cart-expiry");
  panel.prepend(countdown);
  const update = () => {
    const seconds=Math.max(0,Math.ceil(expiration-Date.now()/1000));
    countdown.textContent=seconds?"Próximo vencimiento de carrito: "+Math.floor(seconds/60)+":"+String(seconds%60).padStart(2,"0"):"Reserva de carrito vencida. Actualizando…";
    if(!seconds && !busy) api("state",null,cart);
  };
  update(); tick=setInterval(update,1000);
  const sum = el("div", "priceLine checkout-total");
  sum.append(el("strong", "", invalid?"Subtotal disponible":"Total de productos"), el("strong", "", money(total)));
  panel.append(sum, hint("Esta prueba no incluye envíos."));
  if (state.user?.role === "admin") {
    panel.append(
      hint("Para reservar, ingresá con una cuenta de cliente."),
      btn("Mi cuenta", account, "text"),
    );
    return;
  }
  if (state.orders.some(o=>o.status==="reserved" && o.expires_at>Date.now()/1000)) {
    panel.append(hint("Ya tenés una reserva activa. El carrito se conserva mientras la resolvés."),
      btn("Ver mi reserva", () => api("state", null, orders), "cta"),
      btn("Seguir comprando", () => dialog.close(), "text"));
    return;
  }
  const signature=()=>JSON.stringify(state.cart.map(c=>[c.product_id,c.quantity,state.products.find(x=>x.id===c.product_id)?.price]));
  const shown=signature();
  const shopper=state.user?.email;
  async function confirmCart() {
    if (!state.user) return login(false,cart);
    if (busy || reserve.disabled) return;
    reserve.disabled = true;
    reserve.setAttribute("aria-busy","true");
    reserve.textContent = "Verificando carrito…";
    try {
    let refreshed=false;
    await api("state",null,()=>{refreshed=true});
    if(!refreshed || !reserve.isConnected || !dialog.open) return;
    if (state.user?.email !== shopper || state.user?.role !== "customer") {
      resetSession("La cuenta activa cambió. Volvé a revisar tu carrito antes de reservar.");
      return;
    }
    if (state.orders.some(o=>o.status==="reserved")) {
      cart();
      return;
    }
    if(!state.user || shown!==signature()) {
      cart();
      const note=el("div","cart-update","El carrito cambió. Revisá los precios y las cantidades antes de confirmar.");
      note.setAttribute("role","alert");
      panel.prepend(note);
      return;
    }
    const lines=JSON.parse(shown).sort((a,b)=>a[0]-b[0]);
    reserve.textContent = "Reservando…";
    await api("checkout",{expected_lines:lines},()=>{
      if (dialog.open && reserve.isConnected) orders();
    });
    } finally {
      if (reserve.isConnected) {
        reserve.disabled = false;
        reserve.removeAttribute("aria-busy");
        reserve.textContent = "Reservar por 15 minutos";
      }
    }
  }
  const reserve = btn(
    state.user ? "Reservar por 15 minutos" : "Ingresar para reservar",
    confirmCart,
    "cta",
  );
  reserve.disabled = invalid;
  panel.append(
    hint(
      "Cada artículo está reservado 15 minutos al agregarlo. Confirmá el pedido para disponer de 15 minutos para el pago simulado.",
    ),
    reserve,
    btn("Seguir comprando", () => dialog.close(), "text"),
  );

}
function field(title, type, name, autocomplete) {
  const label = el("label", "", title),
    input = el("input");
  input.type = type;
  input.name = name;
  input.required = true;
  input.autocomplete = autocomplete;
  input.maxLength = type === "password" ? 128 : 254;
  label.append(input);
  return label;
}
function search(previous) {
  const form = el("form"),
    label = field("Nombre o categoría", "search", "q", "off"),
    input = label.lastChild;
  input.value = previous?.term ?? query;
  const feedback = el("div", "search-summary");
  feedback.setAttribute("role","status");
  feedback.setAttribute("aria-live","polite");
  const submit=el("button","cta","Buscar");
  const results=el("section","search-preview");
  const rooms={
    Living:/sofa|manta|almohadon|lampara|mesa auxiliar/,
    Dormitorio:/manta|lampara|espejo|almohadon/,
    Comedor:/jarron|silla|bandeja|vaso|mesa litoral/
  };
  function preview(list,title,limit=4){
    results.replaceChildren(el("strong","",title));
    for(const p of list.slice(0,limit)){
      const action=btn("",()=>detail(p),"search-result");
      action.dataset.view=p.id;
      action.append(photo(p),el("span","",p.name),el("small","",p.stock?money(p.price):"Agotado"));
      results.append(action);
    }
  }
  function explore(){
    delete results.dataset.room;
    results.replaceChildren(el("strong","","Ideas por ambiente"));
    for(const [room,pattern] of Object.entries(rooms)){
      const items=state.products.filter(p=>p.stock>0 && pattern.test(normalize(p.name)));
      if(items.length) results.append(btn(room,()=>{
        input.value="";
        submit.disabled=true;
        results.dataset.room=room;
        preview(items,room+" · "+items.length+(items.length===1?" disponible":" disponibles"),items.length);
        results.append(btn("Otros ambientes",()=>{explore();input.focus()},"text"));
        results.querySelector("button").focus();
      },"room-choice"));
    }
    if(results.childElementCount===1) results.replaceChildren();
  }
  const updateCount = () => {
    const q = input.value.trim();
    delete results.dataset.room;
    const matches=q ? matchingProducts(q) : [];
    const n=matches.length;
    submit.disabled=!q;
    if(!q) explore();
    else if(n) preview(matches,n>4?"Primeros resultados":"Resultados");
    else results.replaceChildren(btn("Limpiar y explorar",()=>{input.value="";updateCount();input.focus()},"text reset-search"));
    feedback.textContent = !q ? "" : !n ? "Sin coincidencias" :
      n === 1 ? "1 producto" : n + " productos";
  };
  input.oninput = updateCount;
  updateCount();
  form.append(label, feedback, submit,results);
  form.onsubmit = (e) => {
    e.preventDefault();
    filter("", input.value.trim());
  };
  show("Buscar", form);
  if(previous?.room) Array.from(results.querySelectorAll(".room-choice")).find(b=>b.textContent===previous.room)?.click();
  input.focus();
}
function maskSecret(){
  panel.querySelector('.account-form .reveal[aria-pressed="true"]')?.click();
}
window.addEventListener("blur", maskSecret);
document.addEventListener("visibilitychange",()=>{if(document.hidden) maskSecret()});
function login(register = false, next = account, address = "") {
  const form = el("form"),
    email = field("Correo electrónico", "email", "email", "email");
  email.lastChild.value=address;
  const pass = field(
    register ? "Contraseña de 12 a 128 caracteres" : "Contraseña",
    "password",
    "password",
    register ? "new-password" : "current-password",
  );
  if (register) {
    const input=pass.lastChild;
    const progress=el("span","pass-progress");
    progress.id="password-help";
    progress.setAttribute("role","status");
    input.setAttribute("aria-describedby",progress.id);
    input.minLength=12;
    const validate = () => {
      const length = Array.from(input.value).length;
      const missing = 12-length;
      const message = missing === 1 ? "Te falta 1 carácter" : "Te faltan " + missing + " caracteres";
      progress.textContent = missing<=0 ? "Cumplís el mínimo" : message;
      input.setAttribute("aria-invalid",String(missing>0));
      input.setCustomValidity(missing>0 ? message : "");
    };
    input.addEventListener("input",validate);
    input.addEventListener("invalid",validate);
    pass.append(progress);
  }
  form.append(
    email,
    pass,
    el("button", "cta", register ? "Crear cuenta" : "Ingresar"),
  );
  const secret=pass.querySelector("input");
  const reveal=btn("Mostrar contraseña",()=>{
    const show=secret.type==="password";
    secret.type=show?"text":"password";
    reveal.textContent=show?"Ocultar contraseña":"Mostrar contraseña";
    reveal.setAttribute("aria-pressed",String(show));
  },"text reveal");
  reveal.setAttribute("aria-pressed","false");

  form.insertBefore(reveal,form.querySelector(".cta"));
  form.className="account-form";
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    const submit = form.querySelector(".cta");
    const original = submit.textContent;
    secret.type = "password";
    reveal.textContent = "Mostrar contraseña";
    reveal.setAttribute("aria-pressed","false");
    form.setAttribute("aria-busy", "true");
    submit.textContent = register ? "Creando cuenta…" : "Ingresando…";
    submit.disabled = reveal.disabled = true;
    email.lastChild.readOnly = secret.readOnly = true;
    await api(
      register ? "register" : "login",
      { email: email.lastChild.value.trim(), password: pass.querySelector("input").value },
      () => {if(dialog.open && form.isConnected) next()},
      msg=>{
        if(!dialog.open || !form.isConnected) return;
        secret.value="";
        secret.type="password";
        secret.dispatchEvent(new Event("input"));
        reveal.textContent="Mostrar contraseña";
        reveal.setAttribute("aria-pressed","false");
        failure(msg);
        secret.focus();
      },
    );
    form.removeAttribute("aria-busy");
    submit.textContent = original;
    submit.disabled = reveal.disabled = false;
    email.lastChild.readOnly = secret.readOnly = false;
  };
  show(
    register ? "Crear cuenta" : "Ingresar",
    form,
    btn(
      register ? "Ya tengo cuenta" : "Crear cuenta",
      () => login(!register, next, email.lastChild.value),
      "text",
    ),
    hint(
      "Versión de prueba. Usá un correo de ejemplo y una contraseña exclusiva.",
    ),
  );
  if (next===cart) panel.append(btn("Volver al carrito",cart,"text return-cart"));
  email.lastChild.focus();
}
function account() {
  if (!state.user) {
    login();
    return;
  }
  show(
    "Mi cuenta",
    el("p", "account-address", state.user.email),
    btn("Mis pedidos", orders, "cta"),
    ...(state.user.role==="customer" ? [btn("Mis asesorías",studio,"text")] : []),
    btn("Ver carrito", cart, "text"),
    btn("Cerrar sesión", () => api("logout", {}, () => dialog.close()), "text"),
  );
  if (state.user.role === "admin") adminLink();
}
function adminLink() {
  const a = el("a", "cta", "Abrir administración");
  a.href = "/admin";
  panel.append(a);
}
function orders() {
  if (!state.user) {
    login(false, orders);
    return;
  }
  if (state.user.role === "admin") {
    show("Pedidos");
    adminLink();
    return;
  }
  const names = {
    reserved: "Reservado",
    paid: "Pago simulado",
    cancelled: "Cancelado",
    expired: "Reserva vencida",
    shipped: "Enviado",
    delivered: "Entregado",
  };
  show("Mis pedidos",btn("Actualizar estado",()=>api("state",null,orders),"text"));
  if (!state.orders.length) panel.append(hint("Todavía no hiciste pedidos."),btn("Ver colección",()=>filter("",""),"cta empty-orders"));
  const timers = [];
  for (const o of state.orders) {
    const row = el("div", "order");
    const orderHeader=el("div","order-heading");
    const badge=el("span","badge",names[o.status] || o.status);
    badge.dataset.status=o.status;
    orderHeader.append(el("strong","","Pedido #"+o.id),badge);
    row.append(orderHeader);
    if (["paid","shipped","delivered"].includes(o.status)) {
      const steps=["Pago simulado","Preparación / despacho","Entregado"];
      const current=["paid","shipped","delivered"].indexOf(o.status);
      const progress=el("ol","order-progress");
      steps.forEach((step,i)=>{
        const li=el("li",i<=current?"complete":"",step);
        if(i===current)li.setAttribute("aria-current","step");
        progress.append(li);
      });
      row.append(progress);
    }
    row.append(hint(new Date(o.created_at * 1000).toLocaleString("es-UY", {timeZone:"America/Montevideo"})));
    for (const i of o.items) {
      const line=el("div","order-line");
      line.append(el("span","",i.quantity+" × "+i.name),el("span","",money(i.price*i.quantity)));
      row.append(line);
    }
    row.append(el("strong", "order-total", "Total " + money(o.total)));
    if (["paid","shipped","delivered"].includes(o.status)) purchaseOptions(row,o);
    if (o.status === "reserved") {
      const counter = el("div", "reservation");
      const label = el("span", "", "Tiempo para pagar");
      const clock = el("strong");
      counter.append(label, clock);
      const resolveOrder = async action => {
        if (busy) return;
        let outdated = false;
        await api("orders/" + o.id + "/" + action, {}, () => {
          if (row.isConnected && dialog.open) orders();
        }, (msg, code) => {
          if (code === 409) outdated = true;
          else failure(msg);
        });
        if (outdated && row.isConnected && dialog.open) {
          await api("state", null, () => {
            if (!row.isConnected || !dialog.open) return;
            orders();
            const note = el("div", "order-update", "El pedido ya cambió de estado. Actualizamos el historial.");
            note.setAttribute("role", "status");
            panel.prepend(note);
          });
        }
      };
      const pay = btn(
        "Simular pago",
        () => resolveOrder("pay"),
        "cta",
      );
      const cancel = btn("Cancelar reserva",
        () => resolveOrder("cancel"), "text");
      const refresh=btn("Actualizar disponibilidad",()=>api("state",null,orders),"refresh-order");
      row.append(counter, pay, cancel,refresh);
      const status=el("small","demo-reminder","Pago de prueba · Sin cargos reales");
      row.insertBefore(status,pay);
      timers.push(() => {
        const s = Math.max(0, Math.ceil(o.expires_at - Date.now() / 1000));
        const expired = s === 0;
        status.hidden=expired;
        refresh.hidden=!expired;
        counter.classList.toggle("urgent",s>0 && s<=120);
        counter.classList.toggle("expired", expired);
        label.textContent = expired ? "Reserva vencida" : "Tiempo para pagar";
        clock.textContent = expired ? "" :
          String(Math.floor(s/60)).padStart(2, "0") + ":" + String(s%60).padStart(2, "0");
        pay.disabled = expired;
        cancel.hidden = expired;
        if (expired) {
          badge.dataset.status="expired";
          badge.textContent=names.expired;
        }
      });
    }
    panel.append(row);
  }
  if (timers.length) {
    const update = () => timers.forEach((t) => t());
    update();
    tick = setInterval(update, 1000);
  }
  panel.append(btn("Volver a mi cuenta", account, "text"));
}
function mobileMenu() {
  const list=el("div","mobile-menu");
  const units=state.cart.reduce((sum,i)=>sum+i.quantity,0);
  for (const [key,label,symbol] of [["search","Buscar","search"],["account","Mi cuenta","user"],["favorites","Favoritos","heart"],["cart","Carrito ("+units+")","bag"],["orders","Mis pedidos","forward"],["categories","Categorías","down"]]) {
    const entry=btn(label,()=>actions[key](),"mobile-menu-link");
    entry.prepend(icon(symbol)); list.append(entry);
  }
  show("Menú",list);
}
const actions = {
  menu:()=>api("state",null,mobileMenu),
  search: () => api("state", null, () => search()),
  account,
  orders: () => api("state", null, orders),
  favorites: () => api("state",null,saved),
  cart: () => api("state", null, cart),
  categories: () => show("Categorías", ...categories()),
};
document
  .querySelectorAll("[data-open]")
  .forEach((b) => (b.onclick = actions[b.dataset.open]));
function initialLoad() {
  const controls=document.querySelectorAll("[data-open], #sort");
  controls.forEach(c=>c.disabled=true);
  grid.setAttribute("aria-busy","true");
  const retry = grid.querySelector(".retry");
  if (retry) {
    retry.disabled=true;
    retry.textContent="Cargando…";
  }
  api("state", null, () => {
    grid.removeAttribute("aria-busy");
    controls.forEach(c=>c.disabled=false);
    window.addEventListener("popstate", restoreProduct);
    restoreProduct();
    if (retry && !dialog.open) grid.querySelector(".item")?.focus();
  }, () => {
    grid.removeAttribute("aria-busy");
    const empty=el("div","empty");
    const message=el("p","","No se pudo cargar la colección.");
    message.setAttribute("role","alert");
    const button=btn("Reintentar",initialLoad,"cta retry");
    empty.append(message,button);
    grid.replaceChildren(empty);
    if (retry) button.focus({ preventScroll: true });
    if (!retry && window.scrollY === 0) {
      const reveal = () => {
        if (empty.isConnected && window.scrollY === 0 &&
            button.getBoundingClientRect().bottom > window.innerHeight) {
          empty.scrollIntoView({ block: "center", behavior: "instant" });
        }
      };
      const afterLayout = () => document.fonts.ready.then(reveal);
      if (document.readyState === "complete") afterLayout();
      else window.addEventListener("load", afterLayout, { once: true });
    }
  });
}
initialLoad();
setInterval(()=>{
  if(document.hidden || busy || dialog.open) return;
  api("state",null);
},30000);
