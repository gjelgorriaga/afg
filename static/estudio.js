"use strict";

function purchaseOptions(row,o) {
  const section=el("section","receipt");
  const base="/api/orders/"+o.id+"/invoice";
  const links=el("div","receipt-links");
  for(const download of [false,true]){
    const link=el("a","",download?"Descargar PDF ↓":"Ver factura ↗");
    link.href=base+(download?"?download=1":"");
    if(download) link.download="AFG-"+o.id+".pdf";
    else {link.target="_blank";link.rel="noopener"}
    links.append(link);
  }
  section.append(el("strong","","Factura de prueba"),hint("Sin validez fiscal · Pago simulado"),links);
  row.append(section);
  const info=()=>o.delivery.method==="pickup"?"Retiro en el local":"DAC · "+o.delivery.address;
  if(o.status!=="paid"){
    if(o.delivery) section.append(el("p","delivery-info",info()));
    return;
  }
  const form=el("form","delivery-options");
  const choices=el("fieldset"),save=el("button","studio-button","Guardar elección");
  choices.append(el("legend","","¿Cómo querés recibir tu compra?"));
  for(const [key,title] of [["pickup","Retiro en el local"],["dac","Envío por DAC"]]){
    const label=el("label","choice");
    const option=el("input");
    option.type="radio";option.name="method";option.value=key;option.required=true;
    option.checked=o.delivery?.method===key;
    label.append(option,title);
    choices.append(label);
  }
  const dest=el("label","","Dirección, localidad y departamento");
  const address=el("textarea");
  address.maxLength=300;
  address.value=o.delivery?.address||"";
  address.placeholder="Usá una dirección ficticia en la prueba";
  dest.append(address);
  const note=hint("");
  const update=()=>{
    const method=form.elements.method.value;
    address.required=method==="dac";
    dest.hidden=!address.required;
    note.textContent=address.required?"Flete a confirmar, no incluido en el total. No se genera una guía real.":"Simulación sin entrega física. La elección se guarda en Mis pedidos.";
    save.disabled=!method;
  };
  form.append(choices,dest,note,save);
  choices.onchange=update;
  update();
  form.onsubmit=async e=>{
    e.preventDefault();
    if(busy)return;
    const method=form.elements.method.value;
    if(method==="dac"&&!address.value.trim()){address.focus();return}
    save.disabled=true;
    await api("orders/"+o.id+"/delivery",{method,address:method==="dac"?address.value.trim():""},()=>{
      if(!row.isConnected||!dialog.open)return;
      orders();
      const target=document.getElementById("delivery-"+o.id);
      target?.focus();
    });
    save.disabled=false;
  };
  if(o.delivery){
    const summary=el("div","delivery-info","Elección guardada · "+info());
    summary.id="delivery-"+o.id;summary.tabIndex=-1;
    const edit=btn("Cambiar entrega",()=>{
      form.hidden=false;summary.hidden=true;edit.hidden=true;
      form.querySelector("input:checked")?.focus();
    },"text");
    section.append(summary,edit);
    form.hidden=true;
  }
  section.append(form);
}

document.querySelectorAll("[data-studio]").forEach(b=>b.onclick=()=>api("state",null,studio));
function studio(){
  if(!state.user){
    show("Asesoramiento",el("p","","Contanos qué ambiente querés renovar. Una diseñadora de interiores y arquitecta podrá revisar tus fotos, objetivos y presupuesto."),
      btn("Ingresar para consultar",()=>login(false,studio),"cta"),
      btn("Crear cuenta",()=>login(true,studio),"text"),hint("Demostración local. Usá datos e imágenes de prueba."));
    return;
  }
  if(state.user.role!=="customer"){show("Asesorías",hint("Las consultas se responden desde Administración."));adminLink();return}
  const form=el("form","studio-form");
  form.innerHTML='<label>¿Qué espacio querés mejorar?<textarea rows="4" name="brief" required maxlength="1200" placeholder="Ej. Quiero sumar luz y espacio de guardado al living."></textarea></label>'+
    '<label>Presupuesto en pesos uruguayos<input name="budget" type="number" required min="1" max="10000000" step="1" inputmode="numeric" placeholder="Ej. 25000"></label>'+
    '<label class="studio-drop">Fotos del ambiente · opcionales<input type="file" multiple accept="image/jpeg,image/png,image/webp"><span>Hasta 4 fotos · JPG, PNG o WebP · 5 MiB y 16 megapíxeles por foto</span></label>'+
    '<div class="studio-pics"></div><small role="status"></small><label class="choice"><input name="consent" type="checkbox" value="yes" required>Autorizo al equipo de AFG a revisar mi consulta y mis fotos para preparar una propuesta.</label>'+
    '<button class="studio-button">Enviar consulta</button>';
  const picker=form.querySelector("[type=file]"),pics=form.querySelector(".studio-pics"),status=form.querySelector("small");
  const files=[];
  function previews(){
    pics.replaceChildren();
    files.forEach((file,i)=>{
      const frame=el("div"),img=el("img");
      img.alt="Foto "+(i+1);
      const url=URL.createObjectURL(file);
      img.onload=img.onerror=()=>URL.revokeObjectURL(url);
      img.src=url;
      frame.append(img,btn("Quitar",()=>{files.splice(i,1);previews()},"text","Quitar foto "+(i+1)));
      pics.append(frame);
    });
    status.textContent=files.length+" de 4 fotos";
  }
  picker.onchange=()=>{
    const batch=Array.from(picker.files);picker.value="";
    if(batch.length+files.length>4){status.textContent="Máximo 4 fotos. Quitá alguna antes de agregar más.";return}
    if(batch.some(f=>!["image/jpeg","image/png","image/webp"].includes(f.type)||f.size>5*1024*1024)){
      status.textContent="Revisá el formato y peso de las fotos.";return;
    }
    files.push(...batch);previews();
  };
  previews();
  form.onsubmit=async e=>{
    e.preventDefault();
    if(busy)return;
    const data=new FormData(form);
    files.forEach(file=>data.append("photos",file));
    const submit=form.querySelector(".studio-button");
    submit.disabled=true;submit.textContent="Enviando…";
    await api("advice",data,()=>{
      if(!dialog.open||!form.isConnected)return;
      studio();
      const note=el("div","delivery-info","Consulta recibida. Consultá la respuesta en Mi cuenta → Mis asesorías.");
      note.setAttribute("role","status");panel.prepend(note);
    });
    submit.disabled=false;submit.textContent="Enviar consulta";
  };
  show("Mis asesorías",hint("Interiorismo y arquitectura · Prueba local. Usá fotos de ejemplo sin personas ni datos privados."));
  for(const item of state.advice||[]){
    const box=el("details","studio-case");
    box.open=!!item.reply;
    box.append(el("summary","","#"+item.id+" · "+(item.reply?"Propuesta recibida":"En revisión")+" · "+money(item.budget)),
      el("p","",item.brief));
    const images=el("div","studio-pics");
    for(let i=0;i<item.photos;i++){
      const img=el("img");img.loading="lazy";img.alt="Ambiente "+(i+1);img.src="/api/advice/"+item.id+"/photo/"+i;
      images.append(img);
    }
    box.append(images);
    if(item.reply)box.append(el("strong","","Propuesta del estudio"),el("p","",item.reply));
    panel.append(box);
  }
  panel.append(el("h3","","Nueva consulta"),form);
}
