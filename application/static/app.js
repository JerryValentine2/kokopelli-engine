const blankState = () => ({
  product_id: "", product_name: "", prompt: "", learning_objective: null,
  history: [], session_status: "new"
});
const state = JSON.parse(localStorage.getItem("kokopelliSession") || "null") || blankState();
const $ = (id) => document.getElementById(id);
function save(){ localStorage.setItem("kokopelliSession", JSON.stringify(state)); }
function render(){
  const active = state.session_status !== "new";
  $("start-panel").classList.toggle("hidden", active);
  $("session-panel").classList.toggle("hidden", !active);
  $("product-name").textContent = state.product_name || state.product_id || "";
  $("objective-text").textContent = state.learning_objective || "";
  $("transcript").innerHTML = "";
  state.history.forEach(t => {
    const el=document.createElement("div"); el.className=`turn ${t.role}`;
    const label=document.createElement("span"); label.className="label";
    label.textContent=t.role==="learner"?"You":"Kokopelli";
    const body=document.createElement("div"); body.textContent=t.message;
    el.append(label,body); $("transcript").appendChild(el);
  });
}
async function loadProducts(){
  try{
    const r=await fetch("/api/products");
    const data=await r.json();
    if(!r.ok) throw new Error(data.error || "Products could not be loaded.");
    const select=$("product"); select.innerHTML="";
    if(!data.products.length){
      select.innerHTML='<option value="">No products available</option>';
      $("status").textContent="No runnable Kokopelli products are currently available.";
      return;
    }
    data.products.forEach(p=>{
      const option=document.createElement("option"); option.value=p.product_id;
      option.textContent=`${p.product_name} (${p.version})`;
      option.dataset.name=p.product_name;
      select.appendChild(option);
    });
    select.disabled=false; $("start-button").disabled=false;
  }catch(e){ $("status").textContent=e.message; }
}
async function send(payload){
  $("status").textContent="";
  document.querySelectorAll("button").forEach(b=>b.disabled=true);
  try{
    const r=await fetch("/api/session",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const data=await r.json();
    if(!r.ok) throw new Error(data.error || "Request failed.");
    state.product_id=data.product_id || state.product_id;
    state.product_name=data.product_name || state.product_name;
    state.learning_objective=data.learning_objective || state.learning_objective;
    state.session_status=data.session_status || "active";
    const guideParts=[];
    if(data.brief_explanation) guideParts.push(data.brief_explanation);
    if(data.learner_message) guideParts.push(data.learner_message);
    if(data.feedback && !guideParts.length) guideParts.push(data.feedback);
    state.history.push({role:"guide",message:guideParts.join("\n\n") || "Response received."});
    save(); render(); $("learner-response").focus();
  }catch(e){ $("status").textContent=e.message; }
  finally{ document.querySelectorAll("button").forEach(b=>b.disabled=false); }
}
$("start-button").addEventListener("click",()=>{
  const select=$("product"); const productId=select.value;
  const prompt=$("topic").value.trim();
  if(!productId){$("status").textContent="Select a product.";return;}
  if(!prompt){$("status").textContent="Enter a topic, question, or practice request.";return;}
  state.product_id=productId;
  state.product_name=select.options[select.selectedIndex].dataset.name || select.options[select.selectedIndex].textContent;
  state.prompt=prompt; state.session_status="new"; state.history=[{role:"learner",message:prompt}];
  send({...state, learner_response:null});
});
$("response-form").addEventListener("submit",(e)=>{
  e.preventDefault(); const answer=$("learner-response").value.trim();
  if(!answer){$("status").textContent="Enter a response.";return;}
  state.history.push({role:"learner",message:answer}); save(); render(); $("learner-response").value="";
  send({...state, learner_response:answer});
});
$("new-session").addEventListener("click",()=>{localStorage.removeItem("kokopelliSession"); location.reload();});
render(); if(state.session_status === "new") loadProducts();
