/* Inventory Management System — Frontend JavaScript */

const API = "/api";

function closeModal() {
    document.getElementById("modal").style.display = "none";
}

function openProductModal() {
    document.getElementById("modal-title").textContent = "Add New Product";
    document.getElementById("modal-body").innerHTML = `
        <div class="form-group">
            <label>Product Name</label>
            <input type="text" id="p-name" placeholder="Wireless Mouse">
        </div>
        <div class="form-group">
            <label>SKU</label>
            <input type="text" id="p-sku" placeholder="ELEC-WM001">
        </div>
        <div class="form-group">
            <label>Category</label>
            <select id="p-category">
                <option value="">— Select —</option>
            </select>
        </div>
        <div class="form-group">
            <label>Price (₹)</label>
            <input type="number" id="p-price" placeholder="499.00" step="0.01">
        </div>
        <div class="form-group">
            <label>Cost (₹)</label>
            <input type="number" id="p-cost" placeholder="250.00" step="0.01">
        </div>
        <div class="form-group">
            <label>Initial Stock</label>
            <input type="number" id="p-stock" value="0">
        </div>
        <div class="form-group">
            <label>Reorder Level</label>
            <input type="number" id="p-reorder" value="10">
        </div>
        <div class="form-group">
            <label>Supplier</label>
            <input type="text" id="p-supplier" placeholder="TechSupply Co">
        </div>
        <button class="btn btn-primary" onclick="saveProduct()">Save Product</button>
    `;
    loadCategories();
    document.getElementById("modal").style.display = "flex";
}

async function loadCategories() {
    const cats = await fetch(`${API}/categories`).then(r => r.json());
    const sel = document.getElementById("p-category");
    sel.innerHTML = `<option value="">— Select —</option>` +
        cats.map(c => `<option value="${c.id}">${c.name}</option>`).join("");
}

async function saveProduct() {
    const body = {
        name: document.getElementById("p-name").value,
        sku: document.getElementById("p-sku").value,
        category_id: parseInt(document.getElementById("p-category").value) || null,
        price: parseFloat(document.getElementById("p-price").value) || 0,
        cost: parseFloat(document.getElementById("p-cost").value) || 0,
        stock: parseInt(document.getElementById("p-stock").value) || 0,
        reorder_level: parseInt(document.getElementById("p-reorder").value) || 10,
        supplier: document.getElementById("p-supplier").value
    };
    const res = await fetch(`${API}/products`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    }).then(r => r.json());
    closeModal();
    if (res.id) { location.reload(); }
    else { alert("Error: " + (res.error || "Failed")); }
}

function openMovementModal() {
    document.getElementById("modal-title").textContent = "Stock Movement";
    document.getElementById("modal-body").innerHTML = `
        <div class="form-group">
            <label>Product</label>
            <select id="m-product"></select>
        </div>
        <div class="form-group">
            <label>Movement Type</label>
            <select id="m-type">
                <option value="inbound">Inbound (Add Stock)</option>
                <option value="outbound">Outbound (Remove Stock)</option>
            </select>
        </div>
        <div class="form-group">
            <label>Quantity</label>
            <input type="number" id="m-qty" value="1" min="1">
        </div>
        <div class="form-group">
            <label>Reason</label>
            <input type="text" id="m-reason" placeholder="Restock from supplier / Sale / Damage">
        </div>
        <button class="btn btn-primary" onclick="saveMovement()">Record Movement</button>
    `;
    loadProductsForMovement();
    document.getElementById("modal").style.display = "flex";
}

async function loadProductsForMovement() {
    const products = await fetch(`${API}/products`).then(r => r.json());
    const sel = document.getElementById("m-product");
    sel.innerHTML = products.map(p => `<option value="${p.id}">${p.name} (${p.sku}) — Stock: ${p.stock}</option>`).join("");
}

async function saveMovement() {
    const body = {
        product_id: parseInt(document.getElementById("m-product").value),
        type: document.getElementById("m-type").value,
        quantity: parseInt(document.getElementById("m-qty").value),
        reason: document.getElementById("m-reason").value
    };
    const res = await fetch(`${API}/movements`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    }).then(r => r.json());
    closeModal();
    if (res.ok) { alert("Movement recorded. New stock: " + res.new_stock); location.reload(); }
    else { alert("Error: " + (res.error || "Failed")); }
}

function openCategoryModal() {
    document.getElementById("modal-title").textContent = "Add Category";
    document.getElementById("modal-body").innerHTML = `
        <div class="form-group">
            <label>Category Name</label>
            <input type="text" id="c-name" placeholder="Electronics">
        </div>
        <div class="form-group">
            <label>Description</label>
            <input type="text" id="c-desc" placeholder="Electronic devices and components">
        </div>
        <button class="btn btn-primary" onclick="saveCategory()">Save Category</button>
    `;
    document.getElementById("modal").style.display = "flex";
}

async function saveCategory() {
    const body = {
        name: document.getElementById("c-name").value,
        description: document.getElementById("c-desc").value
    };
    const res = await fetch(`${API}/categories`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    }).then(r => r.json());
    closeModal();
    if (res.id) { location.reload(); }
}

async function loadAlerts() {
    const alerts = await fetch(`${API}/alerts`).then(r => r.json());
    if (alerts.length === 0) {
        alert("No active alerts. All stock levels are healthy.");
        return;
    }
    let html = "<table class='data-table'><thead><tr><th>Product</th><th>SKU</th><th>Stock</th><th>Message</th><th></th></tr></thead><tbody>";
    alerts.forEach(a => {
        html += `<tr class="row-low">
            <td>${a.product_name}</td><td><code>${a.sku}</code></td>
            <td><strong class="text-red">${a.stock}</strong></td>
            <td>${a.message}</td>
            <td><button class='btn btn-primary btn-sm' onclick="ackAlert(${a.id})">Acknowledge</button></td>
        </tr>`;
    });
    html += "</tbody></table>";
    document.getElementById("modal-body").innerHTML = html;
    document.getElementById("modal-title").textContent = "Low Stock Alerts";
    document.getElementById("modal").style.display = "flex";
}

async function ackAlert(id) {
    await fetch(`${API}/alerts`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({alert_id: id})
    });
    loadAlerts();
}

// Update datetime
function updateDateTime() {
    const now = new Date();
    document.getElementById("datetime").textContent =
        now.toLocaleString("en-IN", {hour: "2-digit", minute: "2-digit", dateStyle: "medium"});
}
updateDateTime();
setInterval(updateDateTime, 1000);
