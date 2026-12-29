"use strict";
const $ = (s) => document.querySelector(s),
  root = $("#root"),
  modal = $("dialog");
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (n) => "$ " + Math.round(n).toLocaleString("es-UY"),
  date = (t) =>
    new Date(t * 1000).toLocaleString("es-UY", {
      timeZone: "America/Montevideo",
    });
const sections = ["Resumen", "Productos", "Pedidos", "Clientes", "Actividad", "Asesorías"];
const statuses = {
  reserved: "Reservado",
  paid: "Pago simulado",
  shipped: "Enviado",
  delivered: "Entregado",
  expired: "Vencido",
  cancelled: "Cancelado",
};
let expiry, refreshedAt;
const clock = () => new Date().toLocaleTimeString("es-UY", {timeZone:"America/Montevideo",hour12:false});
let state,
  tab = 0,
  days = 0,
  timer,
  busy = false;
const btn = (text, key, cl = "") =>
  '<button type="button" class="' +
  cl +
  '" data-key="' +
  key +
  '">' +
  text +
  "</button>";
function notice(t) {
  const el = $("#msg");
  clearTimeout(timer);
  el.textContent = t;
  el.hidden = false;
  timer = setTimeout(() => (el.hidden = true), 4600);
}
async function api(path = "state", data) {
  const method = data ? "POST" : "GET",
    headers = {},
    file = data instanceof FormData;
  if (data) {
    headers["X-CSRF-Token"] = state.csrf;
    if (!file) headers["Content-Type"] = "application/json";
  }
  const res = await fetch("/api/" + path, {
    method,
    headers,
    body: file ? data : JSON.stringify(data),
    cache: "no-store",
  });
  const result = await res.json();
  if (!res.ok) {
    if (res.status === 401 || res.status === 403) {
      await api();
      if (state.user?.role !== "admin") {
        modal.close();
        render();
      }
    }
    const error = Error(result.error || "No se pudo completar la operación");
    error.status = res.status;
    throw error;
  }
  state = result;
  refreshedAt = clock();
  clearTimeout(expiry);
  if (state.user?.role === "admin")
    expiry = setTimeout(() => {
      modal.close();
      modal.replaceChildren();
      root.replaceChildren();
      location.reload();
    }, 901000);
}
async function run(fn) {
  if (busy) return;
  busy = true;
  const loginEmail = $("#auth [name=email]")?.value;
  const navKey = document.activeElement?.closest("nav button")?.dataset.key;
  try {
    const reload = document.activeElement?.dataset?.key === "reload";
    await fn();
    render();
    if (reload) {
      $('[data-key="reload"]')?.focus({preventScroll:true});
      notice("Datos actualizados a las " + refreshedAt);
    }
    if (navKey) document.querySelector("nav .solid")?.focus({preventScroll:true});
  } catch (e) {
    const form = $("#auth");
    if (form && loginEmail !== undefined) {
      form.elements.email.value = loginEmail;
      form.elements.password.type = "password";
      resetReveal(form);
      form.elements.password.value = "";
      form.elements.otp.value = "";
      form.querySelector('[role="alert"]').textContent = e.message;
      form.elements.password.focus();
    } else if (modal.open) {
      const error = $("#error");
      error.textContent = e.message;
      if (e.status===409 && modal.dataset.editing) {
        $("#product .saveBar button").disabled=true;
        const reload=document.createElement("button");
        reload.type="button";
        reload.id="recheck";
        reload.textContent="Descartar borrador y recargar";
        reload.onclick=()=>{
          if (!discardAllowed()) return;
          const id=Number(modal.dataset.editing);
          modal.close();
          run(async ()=>{
            await api();
            const fresh=state.products.find(p=>p.id===id);
            if (fresh) editor(fresh);
          });
        };
        error.append(reload);
      }
      error.focus();
      error.scrollIntoView({block:"center"});
    }
    else notice(e.message);
  } finally {
    busy = false;
  }
}
function resetReveal(form) {
  const visible = form.elements.password.type === "text";
  const reveal = form.querySelector("#reveal");
  reveal.value = visible ? "Ocultar" : "Mostrar";
  reveal.setAttribute("aria-pressed", String(visible));
}
document.addEventListener("paste", e => {
  if (!e.target.matches("#auth [name=otp]")) return;
  const code = e.clipboardData?.getData("text").replace(/\s+/g, "");
  if (/^[0-9]{6}$/.test(code)) {
    e.preventDefault();
    e.target.value = code;
  }
});
function render() {
  document.title = (state.user?.role==="admin" ? sections[tab] : "Ingreso") + " · AFG Administración";
  if (state.user?.role !== "admin") {
    modal.close();
    modal.replaceChildren();
    modal.removeAttribute("data-editing");
    releasePreview();
    pending=undefined;
    dirty=false;
    clearInventory();
    orderQuery=auditQuery="";
    dispatchOnly=false;
    buyerRanking="recent";
    days=0;
    tab=0;
    clearTimeout(timer);
    $("#msg").replaceChildren();
    $("#msg").hidden=true;
    root.innerHTML =
      '<section class="login card"><a class="brand" href="/">AFG</a><small>DECORACIONES · ACCESO PRIVADO</small><h1>Administración</h1>' +
      (state.user
        ? "<p>Cerrá la sesión de cliente para ingresar con tu cuenta de administración.</p>" +
          btn("Cerrar sesión", "logout")
        : '<form id="auth"><label>Correo<input name="email" type="email" autocomplete="username" required></label><label for="adminPassword">Contraseña</label><div class="secret"><input id="adminPassword" name="password" type="password" autocomplete="current-password" required><input type="button" id="reveal" data-key="reveal" aria-controls="adminPassword" aria-pressed="false" value="Mostrar"></div><label>Código del autenticador<input name="otp" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" autocomplete="one-time-code" required></label><div id="authError" role="alert" class="warn"></div><button class="solid">Ingresar</button></form>') +
      '<p><a href="/">← Volver a la tienda</a></p></section>';
    return;
  }
  root.innerHTML =
    '<a href="#section-title" class="skip">Ir a la sección actual</a><header><div class="flex"><span class="brand">AFG</span><small>DECORACIONES &nbsp; / &nbsp; ADMINISTRACIÓN</small></div><div class="flex"><a href="/">Ver tienda ↗</a>' +
    btn("Salir", "logout") +
    '</div></header><main><nav aria-label="Administración">' +
    sections
      .map((t, i) => '<button type="button" data-key="tab:'+i+'"'+(i===tab?' class="solid" aria-current="page"':'')+'>'+t+'</button>' )
      .join("") +
    '</nav><div class="flex spread"><h1 id="section-title" tabindex="-1">' +
    sections[tab] +
    '</h1><div class="flex">' +
    (tab === 1 ? btn("＋ Nuevo producto", "add", "solid") : "") +
    '<div class="refresh">'+btn("Actualizar", "reload")+'<small>Al '+esc(refreshedAt)+'</small></div>' +
    '</div></div><p class="muted">Entorno local · Pagos simulados · Pesos uruguayos</p>' +
    [dashboard, catalog, orders, clients, audit, studioInbox][tab]() +
    "</main>";
  if (tab===1) applyProductFilter();
  if (tab===2) applyOrderQuery();
  if (tab===4) applyAuditQuery();
}
const sum = (a, fn) => a.reduce((s, x) => s + fn(x), 0);
const paid = () =>
  state.orders.filter((o) =>
    ["paid", "shipped", "delivered"].includes(o.status),
  );
let displayedFrom = 0;
const salesForDisplay = () => paid().filter(o=>o.created_at>=displayedFrom);
function dashboard() {
  displayedFrom = days ? Date.now()/1000-days*86400 : 0;
  const sales = salesForDisplay();
  const revenue = sum(sales, (o) => o.total),
    items = sales.flatMap((o) => o.items),
    gross = revenue - sum(items, (i) => i.quantity * i.cost);
  const top = new Map();
  for (const i of items) {
    const key = i.product_id ?? i.name;
    const product = top.get(key) || {name:i.name, count:0};
    product.count += i.quantity;
    top.set(key, product);
  }
  const maxCount = Math.max(1, ...Array.from(top.values(), p=>p.count));
  const low = state.products.filter((p) => p.active && p.stock <= 3)
    .sort((a,b)=>a.stock-b.stock || a.name.localeCompare(b.name, "es"));
  const cards = [
    ["Ventas simuladas", money(revenue)],
    ["Margen bruto", money(gross)],
    ["Pedidos pagos", sales.length],
    ["Ticket promedio", money(revenue / (sales.length || 1))],
    ["Clientes registrados", state.metrics.customers],
    [
      "Reservas vigentes",
      state.orders.filter((o) => o.status === "reserved").length,
    ],
    [
      "Stock publicado al costo",
      money(sum(state.products.filter(p=>p.active), (p) => p.stock * p.cost)),
    ],
    ["Por reponer", low.length, low.length > 0],
  ];
  return (
    '<div class="flex spread"><select aria-label="Período de ventas" id="period">' +
    [0, 1, 7, 30, 365]
      .map(
        (d) =>
          '<option value="' +
          d +
          '" ' +
          (d === days ? "selected" : "") +
          ">" +
          (d === 1
            ? "Últimas 24 horas"
            : d
              ? "Últimos " + d + " días"
              : "Todo el historial") +
          "</option>",
      )
      .join("") +
    "</select>" +
    '<button type="button" data-key="export"'+(sales.length ? '' : ' disabled')+'>'+
    (sales.length ? "Exportar ventas CSV ("+sales.length+")" : "Sin ventas para exportar")+'</button>' +
    '</div>' +
    ['Ventas del período', 'Estado actual'].map((title, index) =>
      '<section class="metrics"><h2>' + title + '</h2><div class="grid">' +
      cards.slice(index*4, index*4+4).map(([k, v, alert],i) =>
        (alert ? '<a class="card restock" href="#stock-bajo">' : '<div class="card">') +
        '<small>' + k + (alert ? ' ↓' : '') + '</small><b class="number">' + v + '</b>' +
        (index && i===2 ? '<small id="archivedValue">Archivado · '+
          money(sum(state.products.filter(p=>!p.active),p=>p.stock*p.cost))+'</small>' : '')+
        (!index && i===1 && revenue ? '<small class="margin-rate'+(gross<0?' loss':'')+'">'+
          (gross<0?"Pérdida bruta · ":"")+(100*gross/revenue).toLocaleString("es-UY",{maximumFractionDigits:1})+" %</small>" : "")+
        (alert ? '</a>' : '</div>')
      ).join('') + '</div></section>'
    ).join('') +
    '<small>El período se aplica a las ventas por fecha del pedido y a los productos más vendidos. Clientes e inventario muestran el estado actual.</small><div class="grid panels"><section class="card"><h2>Más vendidos</h2>' +
    ([...top]
      .sort((a, b) => b[1].count - a[1].count)
      .slice(0, 8)
      .map(
        ([id, {name, count:n}]) =>
          '<div class="row ranked"><span class="grow">' +
          esc(name) + (typeof id==="number" ? " · #"+id : "") +
          "</span>" +
          n +
          ' u.<progress aria-label="Unidades de '+esc(name)+'" value="' +
          n +
          '" max="' +
          maxCount +
          '"></progress></div>',
      )
      .join("") || "Acá vas a ver las primeras ventas.") +
    '</section><section class="card"><h2 id="stock-bajo" tabindex="-1">Stock bajo</h2>' +
    (low
      .map(
        (p) =>
          '<div class="row replenishment"><span class="grow">' +
          esc(p.name) + " · " + (p.stock ? p.stock+" u." : '<b class="warn">Agotado</b>') +
          "</span>" +
          btn("Editar", "edit:" + p.id) +
          "</div>",
      )
      .join("") || "Todos los productos publicados tienen más de 3 unidades.") +
    "</section></div>"
  );
}
let productQuery="", visibility="all", stockChoice="all", categoryChoice="";
const filteringNow = () => Boolean(plain(productQuery) || visibility!=="all" || stockChoice!=="all" || categoryChoice);
function clearInventory(){
  productQuery=categoryChoice="";
  visibility=stockChoice="all";
}
const plain = value => value.trim().normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
function applyProductFilter(){
  $("#visibilityChange").replaceChildren();
  const q = plain(productQuery);
  const filtering = filteringNow();
  document.querySelector("#inventory .saved")?.remove();
  const products = new Map(state.products.map(p=>[p.id,p]));
  let count=0;
  $("#findProduct").value=productQuery;
  $("#visibility").value=visibility;
  $("#stockChoice").value=stockChoice;
  $("#categoryChoice").value=categoryChoice;
  for (const row of document.querySelectorAll("#inventory [data-id]")) {
    const product=products.get(Number(row.dataset.id));
    const matches = (/^#[0-9]+$/.test(q) ? "#"+product.id===q : plain(product.name).includes(q)) &&
      (!categoryChoice || product.category===categoryChoice) &&
      (stockChoice==="all" || (stockChoice==="zero" ? product.stock===0 : product.stock<=3 && product.active)) &&
      (visibility==="all" || product.active===(visibility==="on"));
    row.hidden=!matches;
    row.draggable=!filtering;
    if (matches) count++;
  }
  $("#inventory").classList.toggle("filtered",filtering);
  $("#productCount").textContent = count
    ? count+" de "+products.size+" productos"
    : "Sin coincidencias";
  $("#inventory").hidden=!count;
  $("#sortNotice").hidden=!filtering;
  $("#sortHelp").hidden=filtering;
}
document.addEventListener("input",e=>{
  if (e.target.id==="findProduct"){
    productQuery=e.target.value;
    applyProductFilter();
  }
});
function catalog() {
  const categories=Array.from(new Set(state.products.map(p=>p.category))).sort((a,b)=>a.localeCompare(b,"es"));
  if (!categories.includes(categoryChoice)) categoryChoice="";
  return (
    '<div class="grid"><label class="drop" id="newPhoto"><span class="mouse">＋ Arrastrá una foto para crear un producto</span><span class="touch">＋ Tocá para subir una foto</span><input type="file" accept="image/png,image/jpeg,image/webp" hidden id="photo"></label><div class="drop" id="archive"><span class="mouse">Arrastrá acá un producto para archivarlo</span><span class="touch">Tocá Archivar para ocultar el producto</span></div></div>' +
    '<div class="inventory-tools"><label>Buscar producto<input id="findProduct" type="search" autocomplete="off" placeholder="Nombre o # de producto"></label><label>Estado<select id="visibility"><option value="all">Todos</option><option value="on">Publicados</option><option value="off">Archivados</option></select></label>'+
    '<label>Categoría<select id="categoryChoice"><option value="">Todas</option>'+
    categories.map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join("")+
    '</select></label><label>Stock<select id="stockChoice"><option value="all">Todos</option><option value="low">Por reponer</option><option value="zero">Agotados</option></select></label>'+
    btn("Limpiar","clearFilter")+'</div><div id="productCount" role="status"></div><div id="visibilityChange"></div>' +
    '<small id="sortNotice" hidden>Limpiá los filtros para reordenar.</small><small id="sortHelp"><span class="mouse">Arrastrá un producto sobre otro para cambiar su posición o usá las flechas.</span><span class="touch">Usá las flechas para ordenar los productos.</span></small><section class="card" id="inventory">' +
    state.products
      .map((p, i) => {
        const src =
          p.image || (p.id <= 20 ? "/static/photos/" + p.id + ".webp" : "");
        return (
          '<div class="row" draggable="true" data-id="' +
          p.id +
          '"><span class="grip">⠿</span>' +
          (src
            ? '<img draggable="false" src="' + esc(src) + '" alt="">'
            : '<span class="thumb"></span>') +
          '<div class="grow"><b>' +
          esc(p.name) +
          '</b> <span class="serial">#'+p.id+'</span><small>' +
          esc(p.category) +
          " · " +
          (p.active ? "Publicado" : '<span class="archived">Archivado</span>') +
          "</small>" +
          money(p.price) +
          " · " +
          p.stock +
          " disponibles · " +
          p.reserved +
          ' en reserva</div><div class="flex">' +
          (i ? '<button type="button" data-key="up:'+p.id+'" aria-label="Subir '+esc(p.name)+'">↑</button>' : "") +
          (i < state.products.length - 1 ? '<button type="button" data-key="down:'+p.id+'" aria-label="Bajar '+esc(p.name)+'">↓</button>' : "") +
          btn("Editar", "edit:" + p.id) +
          btn("Duplicar", "copy:" + p.id) +
          btn(p.active ? "Archivar" : "Publicar", "toggle:" + p.id) +
          "</div></div>"
        );
      })
      .join("") +
    "</section>"
  );
}
let dispatchOnly=false, orderQuery="", buyerRanking="recent", auditQuery="";
function applyOrderQuery(){
  const query = plain(orderQuery);
  let shown = 0;
  for (const card of document.querySelectorAll(".order-card")){
    const email = plain(card.querySelector(".order-owner").textContent);
    const exact = query.includes("@") && query.split("@").at(-1).includes(".");
    card.hidden = exact ? email!==query : !email.includes(query) &&
      !(query.startsWith("#") ? "#"+card.dataset.order === query : card.dataset.order.includes(query));
    if (!card.hidden) shown++;
  }
  const mode=query.includes("@") && query.split("@").at(-1).includes(".") ? "Correo exacto" : "Coincidencias";
  $("#orderMatches").textContent = !query ? "" : shown ? mode+" · "+shown : "No encontramos pedidos. Cambiá la búsqueda.";
}
function applyAuditQuery(){
  let shown=0;
  const query = plain(auditQuery);
  for (const row of document.querySelectorAll(".audit-row")){
    row.hidden = !plain(row.textContent).includes(query);
    if (!row.hidden) shown++;
  }
  $("#auditMatches").textContent = shown ? shown+" eventos visibles" : "Sin eventos para esta búsqueda.";
}
document.addEventListener("input",e=>{
  if(e.target.id==="orderQuery"){orderQuery=e.target.value; applyOrderQuery()}
  if(e.target.id==="auditQuery"){auditQuery=e.target.value; applyAuditQuery()}
});
function orders() {
  const pending=state.orders.filter(o=>o.status==="paid");
  const list=dispatchOnly ? pending : state.orders;
  return '<p class="simulation-notice">Simulación de pedidos · Sin cobros reales. No despaches mercadería.</p><div class="order-tabs" aria-label="Filtrar pedidos" role="group">' +
    [state.orders,pending].map((items,i)=>
       '<button type="button" data-key="dispatch:'+i+'" aria-pressed="'+(dispatchOnly===Boolean(i))+'">'+
       (i?"Por enviar":"Todos")+' ('+items.length+')</button>').join("")+
    '</div><input id="orderQuery" type="search" aria-label="Buscar pedido por número o correo" placeholder="Número de pedido o correo" value="'+esc(orderQuery)+'" autocomplete="off">'+
    '<small id="orderMatches" role="status"></small>' + (
    list
      .map(
        (o) =>
          '<section class="card order-card" data-order="'+o.id+'"><div class="flex spread"><b>#' +
          esc(o.id) +
          " · " +
          money(o.total) +
          '</b><span class="badge" data-status="' + esc(o.status) + '">' +
          statuses[o.status] +
          '</span></div><p class="grow"><span class="order-owner">' +
          esc(o.email) + '</span>' +
          " · " +
          date(o.created_at) +
          "</p>" +
          o.items
            .map(
              (i) =>
                '<div class="row spread order-line"><span class="grow">' +
                esc(i.name) +
                " × " +
                i.quantity +
                "</span><b>" +
                money(i.quantity * i.price) +
                "</b></div>",
            )
            .join("") +
          (o.delivery ? '<p class="delivery-info">'+(o.delivery.method==="dac"?"DAC · "+esc(o.delivery.address):"Retiro en el local")+'</p>' : "")+
          (o.status === "paid"
            ? btn("Simular envío", "shipped:" + o.id)
            : o.status === "shipped"
              ? btn("Simular entrega", "delivered:" + o.id)
              : "") +
          "</section>",
      )
      .join("") || (dispatchOnly ? '<p class="card">No hay pedidos por enviar.</p>' : '<p class="card">Aún no hay pedidos.</p>')
  );
}
function clients() {
  const purchases=new Map(state.orders.map(o=>[o.email,{count:0,total:0}]));
  for(const order of paid()){
    const buyer=purchases.get(order.email);
    buyer.count++;
    buyer.total+=order.total;
  }
  const customers=[...purchases];
  if (buyerRanking==="amount") customers.sort((a,b)=>b[1].total-a[1].total);
  if (buyerRanking==="count") customers.sort((a,b)=>b[1].count-a[1].count);
  const rows=customers.map(([email,{count,total}],i)=>{
    const label=count===0 ? "Sin compras pagas" : count===1 ? "1 compra" : count+" compras";
    return '<div class="row buyer"><span class="grow"><button class="buyerOrders" data-key="buyer:'+i+'" aria-label="Ver pedidos de '+esc(email)+'">'+esc(email)+'</button></span><span>'+
      label+'</span><strong>'+money(total)+'</strong></div>';
  });
  return '<div class="card"><h2>Clientes con pedidos</h2>' +
    (rows.length ? '<label>Ordenar por<select id="buyerRanking">'+
    [["recent","Último pedido"],["amount","Mayor importe"],["count","Más compras"]].map(([value,label])=>
    '<option value="'+value+'"'+(buyerRanking===value?' selected':'')+'>'+label+'</option>').join("")+
    '</select></label>' : "") +
    (rows.join("") || "Aún no hay clientes con pedidos.") + "</div>";
}
function audit() {
  return (
    '<div class="card"><label>Buscar en los últimos 100 eventos<input id="auditQuery" type="search" autocomplete="off" value="'+esc(auditQuery)+'" placeholder="Acción, número o fecha"></label><small id="auditMatches" role="status"></small>' +
    (state.audit
      .map(
        (a) =>
          '<div class="row audit-row"><span class="grow">' +
          esc(a.action) +
          "</span><small>" +
          date(a.created_at) +
          "</small></div>",
      )
      .join("") || "Sin actividad reciente.") +
    "</div>"
  );
}
let pending, previewUrl, dirty=false;
function discardAllowed() {
  return !busy && (!dirty || confirm("¿Descartar cambios sin guardar?"));
}
modal.addEventListener("cancel", e => {
  if (!discardAllowed()) e.preventDefault();
});
function updateDraft() {
  const f = $("#product").elements;
  const amount = f.price.valueAsNumber, cost = f.cost.valueAsNumber;
  const margin = $("#marginPreview");
  const valid = f.price.validity.valid && f.cost.validity.valid;
  margin.textContent = valid ? "Margen por unidad · " + money(amount-cost) +
    " ("+((amount-cost)*100/amount).toLocaleString("es-UY",{maximumFractionDigits:1})+" %)" : "";
  margin.classList.toggle("loss", valid && amount < cost);
  $("#length").textContent = f.description.value.length+" / 1.200";
  const reserved=Number($("#stockSplit").dataset.reserved);
  $("#stockSplit").textContent = reserved && f.stock.validity.valid
    ? "En reserva · "+reserved+"   /   Total con reservas · "+(reserved+f.stock.valueAsNumber)
    : "";
  for(const name of ["name","category","description"]){
    const field = f[name];
    field.setCustomValidity(field.value && !field.value.trim() ? "Escribí algo más que espacios." : "");
  }
}
modal.addEventListener("input",e=>{
  if (e.target.id !== "image") {
    dirty=true;
    updateDraft();
  }
});
function releasePreview() {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = undefined;
}
modal.addEventListener("close", () => {
  if (!modal.open) {
    releasePreview();
    pending = undefined;
  }
});
function previewFile(file) {
  if (!file) return;
  const preview = $("#preview");
  $("#undoPhoto").hidden=false;
  releasePreview();
  pending = undefined;
  preview.hidden = true;
  preview.removeAttribute("src");
  $("#filename").textContent = "";
  $("#pick").textContent = "Elegí otra foto";
  if (!["image/jpeg","image/png","image/webp"].includes(file.type) || file.size >= 5*1024*1024) {
    $("#error").textContent = "Elegí una foto JPEG, PNG o WebP de menos de 5 MiB.";
    return;
  }
  dirty=true;
  pending = file;
  $("#error").textContent = "";
  $("#filename").textContent = file.name;
  $("#pick").textContent = "Cambiar foto";
  previewUrl = URL.createObjectURL(file);
  preview.onerror = () => {
    if(pending!==file) return;
    preview.hidden = true;
    $("#error").textContent = "No se pudo leer la foto. Elegí otra.";
    $("#filename").textContent = "";
    pending = undefined;
    releasePreview();
  };
  preview.src = previewUrl;
  preview.hidden = false;
}
function editor(p = {}, file) {
  pending = undefined;
  dirty = false;
  function field(label, key, type = "text") {
    return (
      "<label>" +
      label +
      '<input name="' +
      key +
      '" type="' +
      type +
      '" value="' +
      esc(p[key]) +
      '" required ' +
      (type === "number"
        ? 'min="' + (key === "price" ? 1 : 0) + '" max="10000000" step="1" inputmode="numeric"'
        : key === "name" ? 'maxlength="100"' : 'maxlength="60"') +
      "></label>"
    );
  }
  modal.innerHTML =
    '<form id="product"><div class="flex spread"><h2 id="editorTitle">' +
    (p.id ? "Editar producto" : "Nuevo producto") +
    "</h2>" +
    btn("Cerrar", "close") +
    "</div>" +
    field("Nombre", "name") +
    field("Categoría", "category") +
    '<label>Descripción<textarea name="description" maxlength="1200" aria-describedby="length" required>' +
    esc(p.description) +
    '</textarea></label><small id="length"></small><div class="pair">' +
    field("Precio ($)", "price", "number") +
    field("Costo ($)", "cost", "number") +
    '</div><div id="marginPreview" role="status"></div>' +
    field("Unidades disponibles", "stock", "number") +
    '<small id="stockSplit" data-reserved="'+(p.reserved||0)+'" role="status"></small>'+
    '<details class="spec-editor"><summary>Medidas, materiales y cuidados</summary>' +
    '<small>Opcional. Solo se muestra lo que completes.</small>' +
    '<label>Medidas con unidades<input name="dimensions" maxlength="160" placeholder="Ancho × fondo × alto en cm" value="'+esc(p.dimensions)+'"></label>' +
    '<label>Materiales<textarea name="materials" maxlength="300">'+esc(p.materials)+'</textarea></label>' +
    '<label>Cuidados<textarea name="care" maxlength="600">'+esc(p.care)+'</textarea></label></details>' +
    '<label class="drop" id="upload"><img id="preview" alt="Vista previa de la foto" hidden><span id="filename" role="status"></span><span id="pick">Elegí o arrastrá una foto</span><input id="image" type="file" accept="image/png,image/jpeg,image/webp"></label><button type="button" id="undoPhoto" hidden>Deshacer cambio de foto</button><label><input type="checkbox" name="active" ' +
    ((p.active ?? true) ? "checked" : "") +
    '>Publicado en la tienda</label><div id="error" role="alert" tabindex="-1" class="warn"></div><div class="saveBar"><button class="solid">Guardar producto</button></div></form>';
  $("#undoPhoto").onclick=()=>{
    pending=undefined;
    releasePreview();
    const preview=$("#preview");
    preview.onerror=null;
    const src=p.image || (p.id<=20 ? "/static/photos/"+p.id+".webp" : "");
    if (src) preview.src=src;
    else preview.removeAttribute("src");
    preview.hidden=!src;
    $("#filename").textContent="";
    $("#pick").textContent=src?"Cambiar foto":"Elegí o arrastrá una foto";
    $("#undoPhoto").hidden=true;
    $("#image").focus();
  };
  modal.dataset.editing = p.id || "";
  modal.setAttribute("aria-labelledby","editorTitle");
  updateDraft();
  modal.showModal();
  modal.scrollTop = 0;
  if (file) previewFile(file);
  else if (p.image || p.id<=20) {
    $("#preview").src = p.image || "/static/photos/" + p.id + ".webp";
    $("#preview").hidden = false;
    $("#pick").textContent = "Cambiar foto";
  }
}
document.addEventListener("submit", (e) => {
  e.preventDefault();
  if(e.target.matches(".studio-response")){
    const form=e.target, reply=form.elements.reply.value.trim();
    if(!reply) return notice("Escribí una propuesta.");
    return run(async()=>{
      await api("admin/advice/"+form.dataset.id,{reply});
      notice("Propuesta guardada. Ya está disponible en la cuenta del cliente.");
    });
  }
  const data = Object.fromEntries(new FormData(e.target));
  run(async () => {
    if (e.target.id === "auth") {
      await api("login", data);
      return;
    }
    const old = state.products.map((p) => p.id);
    for (const k of ["stock", "cost", "price"]) data[k] = Number(data[k]);
    data.active = !!data.active;
    if (modal.dataset.editing) {
      data.id = Number(modal.dataset.editing);
      data.expected_stock = state.products.find((p) => p.id === data.id).stock;
    }
    await api("admin/products", data);
    const id = data.id || state.products.find((p) => !old.includes(p.id)).id;
    modal.dataset.editing = id;
    if (pending) {
      const f = new FormData();
      f.append("image", pending);
      try {
        await api("admin/products/" + id + "/image", f);
      } catch (err) {
        render();
        throw Error("Datos guardados. Foto pendiente. " + err.message);
      }
    }
    modal.close();
    requestAnimationFrame(() => {
      const row = document.querySelector('[data-id="' + id + '"]');
      if (!row || row.hidden) return notice("Producto guardado.");
      const status=document.createElement("div");
      status.className="saved";
      status.setAttribute("role","status");
      row.before(status);
      status.textContent="✓ Producto guardado";
      status.scrollIntoView({block:"center"});
    });
  });
});
function move(id, target) {
  if (filteringNow()) return;
  const ids = state.products.map((p) => p.id),
    i = ids.indexOf(id);
  if (i < 0 || target < 0 || i === target || target >= ids.length) return;
  ids.splice(i, 1);
  ids.splice(target, 0, id);
  run(async () => {
    await api("admin/reorder", { ids });
    requestAnimationFrame(()=>{
      const row = document.querySelector('#inventory [data-id="'+id+'"]');
      if(!row) return;
      const direction = target<i ? "up:" : "down:";
      const focus = row.querySelector('[data-key="'+direction+id+'"]') ||
        row.querySelector('[data-key^="up:"],[data-key^="down:"]');
      focus?.focus({preventScroll:true});
      row.scrollIntoView({block:"nearest"});
      notice("Posición "+(target+1)+" de "+ids.length);
    });
  });
}
function toggle(p) {
  if (
    !p.active ||
    confirm("¿Archivar " + p.name + "? Podés volver a publicarlo.")
  )
    run(async () => {
      await api("admin/products", { id: p.id, active: !p.active });
      requestAnimationFrame(() => {
        const area=$("#visibilityChange");
        if(!area) return;
        const row=document.querySelector('#inventory [data-id="'+p.id+'"]');
        const target=row?.querySelector('[data-key="toggle:'+p.id+'"]');
        if (!row?.hidden) {
          target?.focus({preventScroll:true});
          return;
        }
        const status=document.createElement("div");
        status.setAttribute("role","status");
        status.textContent=(p.active?"Archivaste ":"Publicaste ")+p.name+".";
        if ($("#inventory").hidden)
          status.textContent += plain(productQuery)
            ? " No quedan coincidencias en este filtro."
            : " No quedan productos "+(p.active?"publicados.":"archivados.");
        const reveal=document.createElement("button");
        reveal.type="button";
        reveal.value=p.active?"Ver archivados":"Ver publicados";
        reveal.onclick=()=>{
          visibility=p.active?"off":"on";
          applyProductFilter();
          target?.focus();
          row.scrollIntoView({block:"center"});
        };
        area.replaceChildren(status,reveal);
        reveal.focus();
      });
    });
}
document.addEventListener("click", (e) => {
  const key = e.target.closest("[data-key]")?.dataset.key;
  if (!key || busy) return;
  const [a, v] = key.split(":"),
    id = Number(v),
    p = state.products.find((x) => x.id === id);
  if (a === "reveal") {
    const form = $("#auth");
    const input = form.elements.password;
    input.type = input.type === "password" ? "text" : "password";
    resetReveal(form);
  }
  if (a === "buyer") {
    orderQuery=e.target.closest("[data-key]").textContent;
    dispatchOnly=false;
    tab=2;
    render();
    $("#orderQuery").focus();
  }
  if (a === "tab") {
    if(tab!==id && id===2) orderQuery="";
    tab = id;
    run(() => api());
  }
  if (a === "reload") run(() => api());
  if (a === "dispatch") {
    dispatchOnly=Boolean(id);
    render();
    document.querySelector(".order-tabs [aria-pressed=true]").focus({preventScroll:true});
  }
  if (a === "clearFilter") {
    clearInventory();
    applyProductFilter();
    $("#findProduct").focus();
  }
  if (a === "logout") {
    dispatchOnly=false;
    orderQuery=auditQuery="";
    buyerRanking="recent";
    days=0;
    clearInventory();
    tab = 0;
    run(() => api("logout", {}));
  }
  if (a === "edit" || a === "add") editor(p);
  if (a === "copy" && p) {
    editor({name:("Copia de "+p.name).slice(0,100),category:p.category,
            description:p.description,dimensions:p.dimensions,materials:p.materials,care:p.care,price:p.price,cost:p.cost,stock:0,active:false});
    $("#product [name=name]").select();
  }
  if (a === "close" && discardAllowed()) modal.close();
  if (a === "toggle") toggle(p);
  if (a === "up" || a === "down")
    move(id, state.products.indexOf(p) + (a === "up" ? -1 : 1));
  if (
    ["shipped", "delivered"].includes(a) &&
    confirm("¿Simular "+(a==="shipped" ? "envío" : "entrega")+" del pedido #"+id+"? Esta acción cambia el estado de la prueba.")
  )
    run(() => api("admin/orders/" + v, { status: a }));
  if (a === "export") {
    const rows = salesForDisplay()
      .map((o) =>
        [o.id, date(o.created_at), statuses[o.status], o.total].join(";"),
      );
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob(
        ["\ufeffPedido;Fecha;Estado;Total UYU\r\n" + rows.join("\r\n")],
        { type: "text/csv" },
      ),
    );
    link.download = "ventas-" + (days ? days+"d" : "historial") + ".csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.id==="buyerRanking"){
    buyerRanking=t.value;
    render();
    $("#buyerRanking").focus({preventScroll:true});
  }
  if (t.id==="stockChoice" || t.id==="categoryChoice") {
    if(t.id==="stockChoice") stockChoice=t.value;
    else categoryChoice=t.value;
    applyProductFilter();
  }
  if (t.id==="visibility"){
    visibility=t.value;
    applyProductFilter();
  }
  if (t.id === "period") {
    days = Number(t.value);
    render();
    $("#period").focus({preventScroll:true});
  }
  if (t.id === "image") {
    previewFile(t.files[0]);
    t.value="";
  }
  if (t.id === "photo" && t.files[0]) {
    editor({}, t.files[0]);
    t.value = "";
  }
});
let dragged = null;
document.addEventListener("dragstart", (e) => {
  dragged = Number(e.target.closest("[data-id]")?.dataset.id) || null;
  if (dragged) e.dataTransfer.setData("text/plain", String(dragged));
});
document.addEventListener("dragend", () => (dragged = null));
for (const event of ["dragover", "dragleave", "drop"])
  document.addEventListener(event, (e) => {
    e.preventDefault();
    const zone = e.target.closest(".drop,[data-id]");
    if (!zone) return;
    zone.classList.toggle("over", event === "dragover");
    if (event !== "drop") return;
    const file = e.dataTransfer.files[0];
    if (file && zone.id === "newPhoto") editor({}, file);
    if (file && zone.id === "upload") {
      previewFile(file);
    }
    if (dragged && zone.id === "archive") {
      const p = state.products.find((p) => p.id === dragged);
      if (p?.active) toggle(p);
    }
    if (dragged && zone.dataset.id)
      move(
        dragged,
        state.products.findIndex((p) => p.id === Number(zone.dataset.id)),
      );
    dragged = null;
  });
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
run(() => api());

function studioInbox(){
  if(!state.advice?.length) return '<p class="card">Todavía no recibiste consultas de interiorismo.</p>';
  return state.advice.map(item=>{
    const photos=Array.from({length:item.photos},(_,i)=>
      '<a target="_blank" rel="noopener" href="/api/advice/'+item.id+'/photo/'+i+'"><img loading="lazy" alt="Ampliar foto '+(i+1)+'" src="/api/advice/'+item.id+'/photo/'+i+'"></a>').join("");
    return '<section class="card studio-case"><div class="kicker">Consulta #'+item.id+' · '+(item.reply?"Respondida":"Pendiente")+
      '</div><h2>'+esc(item.email)+'</h2><strong>Presupuesto · '+money(item.budget)+' UYU</strong><p>'+esc(item.brief)+
      '</p><div class="studio-pics">'+photos+'</div><form class="studio-response" data-id="'+item.id+'"><label>Propuesta de interiorismo<textarea required name="reply" maxlength="2000" rows="5">'+
      esc(item.reply)+'</textarea></label><button class="solid">'+(item.reply?"Actualizar propuesta":"Responder consulta")+'</button></form></section>';
  }).join("");
}
