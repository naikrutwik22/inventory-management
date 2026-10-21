/**
 * VyaparAI Kirana - Professional Inventory & Logistics Dashboard
 * Complete Frontend Logic, POS, Analytics, Wholesaler Network & AI Prototypes
 */

// ==========================================================================
// 1. Initial Kirana Realistic Sample Data Store
// ==========================================================================

const SAMPLE_PRODUCTS = [
  {
    id: "PRD-001",
    name: "Aashirvaad Shudh Chakki Atta",
    packSize: "5 kg",
    category: "Staples & Grains",
    sku: "SKU-ATT-001",
    barcode: "8901030882104",
    costPrice: 215.00,
    sellingPrice: 245.00,
    stock: 8,
    reorderLevel: 15,
    unit: "Pouch",
    supplier: "Metro Cash & Carry",
    emoji: "🌾"
  },
  {
    id: "PRD-002",
    name: "Fortune Sunlite Sunflower Oil",
    packSize: "1 Litre",
    category: "Edible Oils",
    sku: "SKU-OIL-002",
    barcode: "8906007281012",
    costPrice: 128.00,
    sellingPrice: 148.00,
    stock: 6,
    reorderLevel: 12,
    unit: "Pouch",
    supplier: "Shree Ganesh Mandi Traders",
    emoji: "🌻"
  },
  {
    id: "PRD-003",
    name: "Tata Salt Vacuum Evaporated",
    packSize: "1 kg",
    category: "Staples & Grains",
    sku: "SKU-SLT-003",
    barcode: "8901058852370",
    costPrice: 22.00,
    sellingPrice: 28.00,
    stock: 45,
    reorderLevel: 20,
    unit: "Packet",
    supplier: "Metro Cash & Carry",
    emoji: "🧂"
  },
  {
    id: "PRD-004",
    name: "Maggi 2-Minute Masala Noodles",
    packSize: "70 g",
    category: "Snacks & Beverages",
    sku: "SKU-MAG-004",
    barcode: "8901058843217",
    costPrice: 11.50,
    sellingPrice: 14.00,
    stock: 96,
    reorderLevel: 30,
    unit: "Packet",
    supplier: "Nestle Super Stockist Pune",
    emoji: "🍜"
  },
  {
    id: "PRD-005",
    name: "Amul Butter Pasteurized",
    packSize: "500 g",
    category: "Dairy & Bakery",
    sku: "SKU-BTR-005",
    barcode: "8901262010153",
    costPrice: 242.00,
    sellingPrice: 275.00,
    stock: 14,
    reorderLevel: 10,
    unit: "Block",
    supplier: "Gujarat Amul Dairy Distributor",
    emoji: "🧈"
  },
  {
    id: "PRD-006",
    name: "Parle-G Gold Biscuits",
    packSize: "1 kg",
    category: "Snacks & Beverages",
    sku: "SKU-PAR-006",
    barcode: "8901719101254",
    costPrice: 94.00,
    sellingPrice: 110.00,
    stock: 32,
    reorderLevel: 15,
    unit: "Family Pack",
    supplier: "Parle Agency Camp",
    emoji: "🍪"
  },
  {
    id: "PRD-007",
    name: "Surf Excel Easy Wash Detergent",
    packSize: "1 kg",
    category: "Personal & Home Care",
    sku: "SKU-SRF-007",
    barcode: "8901030612145",
    costPrice: 118.00,
    sellingPrice: 139.00,
    stock: 22,
    reorderLevel: 12,
    unit: "Pouch",
    supplier: "HUL Distributor Pune South",
    emoji: "🧼"
  },
  {
    id: "PRD-008",
    name: "Dettol Antiseptic Liquid",
    packSize: "250 ml",
    category: "Personal & Home Care",
    sku: "SKU-DET-008",
    barcode: "8901396112019",
    costPrice: 132.00,
    sellingPrice: 156.00,
    stock: 5,
    reorderLevel: 8,
    unit: "Bottle",
    supplier: "Reckitt Benckiser Agency",
    emoji: "🧴"
  },
  {
    id: "PRD-009",
    name: "MDH Deggi Mirch Powder",
    packSize: "100 g",
    category: "Spices & Masalas",
    sku: "SKU-MDH-009",
    barcode: "8901282110291",
    costPrice: 68.00,
    sellingPrice: 82.00,
    stock: 4,
    reorderLevel: 10,
    unit: "Box",
    supplier: "Shree Ganesh Mandi Traders",
    emoji: "🌶️"
  },
  {
    id: "PRD-010",
    name: "Everest Garam Masala",
    packSize: "100 g",
    category: "Spices & Masalas",
    sku: "SKU-EVR-010",
    barcode: "8901786100523",
    costPrice: 72.00,
    sellingPrice: 88.00,
    stock: 18,
    reorderLevel: 12,
    unit: "Box",
    supplier: "Shree Ganesh Mandi Traders",
    emoji: "🍲"
  },
  {
    id: "PRD-011",
    name: "Taj Mahal Tea Leaves",
    packSize: "500 g",
    category: "Snacks & Beverages",
    sku: "SKU-TEA-011",
    barcode: "8901030385926",
    costPrice: 280.00,
    sellingPrice: 325.00,
    stock: 11,
    reorderLevel: 8,
    unit: "Box",
    supplier: "HUL Distributor Pune South",
    emoji: "☕"
  },
  {
    id: "PRD-012",
    name: "Premium Unpolished Toor Dal",
    packSize: "1 kg",
    category: "Staples & Grains",
    sku: "SKU-DAL-012",
    barcode: "8906012440192",
    costPrice: 142.00,
    sellingPrice: 168.00,
    stock: 28,
    reorderLevel: 15,
    unit: "Pouch",
    supplier: "Shree Ganesh Mandi Traders",
    emoji: "🥣"
  },
  {
    id: "PRD-013",
    name: "Daawat Rozana Basmati Rice",
    packSize: "5 kg",
    category: "Staples & Grains",
    sku: "SKU-RCE-013",
    barcode: "8901537001428",
    costPrice: 360.00,
    sellingPrice: 420.00,
    stock: 12,
    reorderLevel: 10,
    unit: "Bag",
    supplier: "Metro Cash & Carry",
    emoji: "🍚"
  },
  {
    id: "PRD-014",
    name: "Vim Dishwash Bar",
    packSize: "300 g",
    category: "Personal & Home Care",
    sku: "SKU-VIM-014",
    barcode: "8901030018244",
    costPrice: 24.00,
    sellingPrice: 30.00,
    stock: 50,
    reorderLevel: 25,
    unit: "Bar",
    supplier: "HUL Distributor Pune South",
    emoji: "🧽"
  },
  {
    id: "PRD-015",
    name: "Haldiram's Nagpur Bhujia Sev",
    packSize: "400 g",
    category: "Snacks & Beverages",
    sku: "SKU-HLD-015",
    barcode: "8904004401825",
    costPrice: 95.00,
    sellingPrice: 115.00,
    stock: 24,
    reorderLevel: 15,
    unit: "Pouch",
    supplier: "Haldiram Agency Pune",
    emoji: "🥨"
  },
  {
    id: "PRD-016",
    name: "Colgate Strong Teeth Toothpaste",
    packSize: "200 g",
    category: "Personal & Home Care",
    sku: "SKU-CLG-016",
    barcode: "8901314010243",
    costPrice: 98.00,
    sellingPrice: 118.00,
    stock: 35,
    reorderLevel: 14,
    unit: "Tube",
    supplier: "Colgate Palmolive Agency",
    emoji: "🪥"
  }
];

const SAMPLE_SALES = [
  {
    id: "INV-2026-1042",
    time: "10 mins ago",
    date: "14 Oct 2026, 06:55 PM",
    customer: "Kiran Sharma (Walk-in)",
    items: [
      { name: "Aashirvaad Chakki Atta 5kg", qty: 1, price: 245.00 },
      { name: "Tata Salt 1kg", qty: 2, price: 28.00 },
      { name: "Maggi Masala Noodles 70g", qty: 4, price: 14.00 }
    ],
    total: 357.00,
    paymentMode: "UPI"
  },
  {
    id: "INV-2026-1041",
    time: "32 mins ago",
    date: "14 Oct 2026, 06:33 PM",
    customer: "Sunil Deshmukh (Khata #44)",
    items: [
      { name: "Fortune Sunflower Oil 1L", qty: 2, price: 148.00 },
      { name: "Toor Dal Premium 1kg", qty: 1, price: 168.00 },
      { name: "MDH Deggi Mirch 100g", qty: 1, price: 82.00 }
    ],
    total: 546.00,
    paymentMode: "Khata"
  },
  {
    id: "INV-2026-1040",
    time: "1 hour ago",
    date: "14 Oct 2026, 06:05 PM",
    customer: "Anita Patil (Counter)",
    items: [
      { name: "Amul Butter 500g", qty: 1, price: 275.00 },
      { name: "Taj Mahal Tea 500g", qty: 1, price: 325.00 }
    ],
    total: 600.00,
    paymentMode: "Cash"
  },
  {
    id: "INV-2026-1039",
    time: "2 hours ago",
    date: "14 Oct 2026, 05:12 PM",
    customer: "Rahul More (Walk-in)",
    items: [
      { name: "Parle-G Gold 1kg", qty: 1, price: 110.00 },
      { name: "Haldiram's Bhujia 400g", qty: 1, price: 115.00 },
      { name: "Vim Dishwash Bar 300g", qty: 2, price: 30.00 }
    ],
    total: 285.00,
    paymentMode: "UPI"
  },
  {
    id: "INV-2026-1038",
    time: "3 hours ago",
    date: "14 Oct 2026, 04:20 PM",
    customer: "Vijay Kulkarni (Counter)",
    items: [
      { name: "Daawat Basmati Rice 5kg", qty: 1, price: 420.00 },
      { name: "Tata Salt 1kg", qty: 1, price: 28.00 }
    ],
    total: 448.00,
    paymentMode: "Cash"
  }
];

const WHOLESALER_POOLS = [
  {
    id: "POOL-882",
    product: "Aashirvaad Chakki Atta (Bulk 50kg bags)",
    category: "Staples & Grains",
    cluster: "Warje - Kothrud Kirana Union",
    currentQty: 420,
    targetQty: 500,
    unit: "kg",
    participatingStores: 7,
    discountTier: "14% Bulk Rebate",
    estSavings: 3850,
    wholesaler: "Metro Cash & Carry (Katraj Hub)",
    status: "Active - 84% Filled"
  },
  {
    id: "POOL-883",
    product: "Fortune Sunlite Sunflower Oil (15L Tin)",
    category: "Edible Oils",
    cluster: "Warje Market Kirana Pool",
    currentQty: 18,
    targetQty: 20,
    unit: "Tins",
    participatingStores: 5,
    discountTier: "11% Mandi Direct Rate",
    estSavings: 2940,
    wholesaler: "Shree Ganesh Mandi Traders",
    status: "Finalizing - 90% Filled"
  },
  {
    id: "POOL-884",
    product: "Tata Salt Vacuum Evaporated (1000kg pallet)",
    category: "Staples & Grains",
    cluster: "South Pune MSME Retailers",
    currentQty: 1000,
    targetQty: 1000,
    unit: "kg",
    participatingStores: 11,
    discountTier: "16% Factory Direct Tier",
    estSavings: 5600,
    wholesaler: "Tata Consumer Regional Stockist",
    status: "PO Dispatched 🚚"
  }
];

const WHOLESALERS_DIRECTORY = [
  {
    name: "Metro Cash & Carry - Katraj Hub",
    type: "Organized B2B Wholesale Club",
    categories: "Staples, Branded Groceries, Dairy, Toiletries",
    minOrder: 10000,
    deliveryHours: "24-48 Hours",
    phone: "+91 20 6712 4000",
    rating: "4.8 ★"
  },
  {
    name: "Shree Ganesh Mandi Traders - Market Yard",
    type: "APMC Mandi Grain & Oil Specialist",
    categories: "Wheat, Rice, Pulses, Loose Spices, Edible Oils",
    minOrder: 5000,
    deliveryHours: "Same Day (Local Pune)",
    phone: "+91 98220 54120",
    rating: "4.7 ★"
  },
  {
    name: "Hindustan Unilever Super Stockist - Pune South",
    type: "Authorized FMCG Distributor",
    categories: "Surf Excel, Lifebuoy, Vim, Taj Mahal Tea, Dove",
    minOrder: 8000,
    deliveryHours: "48 Hours Scheduled",
    phone: "+91 20 2445 8890",
    rating: "4.9 ★"
  }
];

// ==========================================================================
// 2. State Management & Storage
// ==========================================================================

const State = {
  store: {
    name: "Lakshmi Kirana & Gen.",
    location: "Jodhpur, Rajasthan",
    owner: "Ramesh Patel"
  },
  products: [],
  sales: [],
  activeView: 'overview',
  cart: [],
  cartCustomerName: '',
  cartCustomerPhone: '',
  cartPaymentMode: 'UPI',
  productSearchTerm: '',
  categoryFilter: 'ALL',
  stockStatusFilter: 'ALL',
  productSortBy: 'name-asc',
  charts: {
    hourlySales: null,
    categoryDoughnut: null,
    weeklyTrends: null,
    marginBar: null
  },
  notifications: [
    { id: 1, title: "Low Stock Warning", message: "Aashirvaad Atta 5kg is at 8 pouches (Reorder level: 15)", type: "warning", unread: true },
    { id: 2, title: "Wholesale Pool Dispatched", message: "Pool #POOL-884 for Tata Salt pallet has been dispatched from Regional Mandi", type: "info", unread: true },
    { id: 3, title: "Demand Spike Forecast", message: "Weekend festival demand expected to increase Tea and Snacks by 35%", type: "ai", unread: true }
  ],
  aiPrototype: {
    detectedProduct: null,
    selectedLanguage: "Hindi",
    isRecording: false
  }
};

// Initialize or load from localStorage
function initDataStore() {
  const savedStore = localStorage.getItem('vyapar_store');
  if (savedStore) {
    try {
      State.store = JSON.parse(savedStore);
    } catch (e) {
      State.store = { name: "Lakshmi Kirana & Gen.", location: "Jodhpur, Rajasthan", owner: "Ramesh Patel" };
    }
  } else {
    State.store = { name: "Lakshmi Kirana & Gen.", location: "Jodhpur, Rajasthan", owner: "Ramesh Patel" };
    saveStore();
  }

  const savedProducts = localStorage.getItem('vyapar_products');
  if (savedProducts) {
    try {
      State.products = JSON.parse(savedProducts);
    } catch (e) {
      State.products = [...SAMPLE_PRODUCTS];
    }
  } else {
    State.products = [...SAMPLE_PRODUCTS];
    saveProducts();
  }

  const savedSales = localStorage.getItem('vyapar_sales');
  if (savedSales) {
    try {
      State.sales = JSON.parse(savedSales);
    } catch (e) {
      State.sales = [...SAMPLE_SALES];
    }
  } else {
    State.sales = [...SAMPLE_SALES];
    saveSales();
  }
}

function saveStore() {
  localStorage.setItem('vyapar_store', JSON.stringify(State.store));
}

function saveProducts() {
  localStorage.setItem('vyapar_products', JSON.stringify(State.products));
}

function saveSales() {
  localStorage.setItem('vyapar_sales', JSON.stringify(State.sales));
}

// Store Location Management & Auto-Detection
function openLocationModal() {
  const modal = document.getElementById('locationModalBackdrop');
  if (modal) {
    const inputName = document.getElementById('inputStoreName');
    const inputLoc = document.getElementById('inputStoreLocation');
    if (inputName) inputName.value = State.store.name;
    if (inputLoc) inputLoc.value = State.store.location;
    const detectedInfo = document.getElementById('detectedLocationInfo');
    if (detectedInfo) detectedInfo.textContent = State.store.location;
    modal.classList.add('active');
  }
}

function closeLocationModal() {
  const modal = document.getElementById('locationModalBackdrop');
  if (modal) modal.classList.remove('active');
}

function saveLocationForm(e) {
  if (e) e.preventDefault();
  const inputName = document.getElementById('inputStoreName');
  const inputLoc = document.getElementById('inputStoreLocation');
  const newName = (inputName && inputName.value.trim()) || State.store.name;
  const newLoc = (inputLoc && inputLoc.value.trim()) || State.store.location;
  updateStoreLocation(newLoc, newName);
  closeLocationModal();
  showToast("Store Location Updated", `Location set to ${newLoc}`, "success");
}

function updateStoreLocation(newLocation, newName) {
  if (newName) State.store.name = newName;
  if (newLocation) State.store.location = newLocation;
  saveStore();
  applyStoreLocationToUI();
}

function applyStoreLocationToUI() {
  const sidebarName = document.getElementById('sidebarStoreName');
  if (sidebarName) sidebarName.textContent = State.store.name;

  const sidebarLoc = document.getElementById('sidebarStoreLocation');
  if (sidebarLoc) sidebarLoc.textContent = State.store.location;

  const bannerLocTag = document.getElementById('bannerLocationTag');
  if (bannerLocTag) bannerLocTag.textContent = `📍 ${State.store.location}`;

  const cityName = State.store.location.split(',')[0].trim();

  const bannerGreeting = document.getElementById('bannerGreetingText');
  if (bannerGreeting) {
    bannerGreeting.textContent = `${cityName} store traffic is steady. 3 high-velocity products need restock procurement before evening peak rush (6 PM - 9 PM).`;
  }

  const userRoleBranch = document.getElementById('userRoleBranch');
  if (userRoleBranch) {
    userRoleBranch.textContent = `Owner • ${cityName} Branch`;
  }

  const detectedInfo = document.getElementById('detectedLocationInfo');
  if (detectedInfo) detectedInfo.textContent = State.store.location;
}

async function detectUserLocation(silent = false) {
  const infoEl = document.getElementById('detectedLocationInfo');
  if (infoEl) infoEl.textContent = "Detecting current location via GPS/Network...";

  // 1. Try HTML5 Geolocation API
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const lat = pos.coords.latitude;
          const lon = pos.coords.longitude;
          const res = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lon}`);
          if (res.ok) {
            const data = await res.json();
            const addr = data.address || {};
            const city = addr.city || addr.town || addr.village || addr.suburb || addr.state_district || "Local Area";
            const state = addr.state || "";
            const locStr = state ? `${city}, ${state}` : city;
            updateStoreLocation(locStr);
            const inputLoc = document.getElementById('inputStoreLocation');
            if (inputLoc) inputLoc.value = locStr;
            if (!silent) showToast("Location Detected", `Location set to ${locStr}`, "success");
            return;
          }
        } catch (e) {
          fallbackIpLocation(silent);
        }
      },
      (err) => {
        fallbackIpLocation(silent);
      },
      { timeout: 4000 }
    );
  } else {
    fallbackIpLocation(silent);
  }
}

async function fallbackIpLocation(silent = false) {
  try {
    const res = await fetch('http://ip-api.com/json');
    if (res.ok) {
      const data = await res.json();
      if (data.city && data.regionName) {
        const locStr = `${data.city}, ${data.regionName}`;
        updateStoreLocation(locStr);
        const inputLoc = document.getElementById('inputStoreLocation');
        if (inputLoc) inputLoc.value = locStr;
        if (!silent) showToast("Location Detected", `Location set to ${locStr}`, "success");
        return;
      }
    }
  } catch (e) {
    try {
      const res2 = await fetch('https://ipapi.co/json/');
      if (res2.ok) {
        const data2 = await res2.json();
        if (data2.city && data2.region) {
          const locStr = `${data2.city}, ${data2.region}`;
          updateStoreLocation(locStr);
          const inputLoc = document.getElementById('inputStoreLocation');
          if (inputLoc) inputLoc.value = locStr;
          if (!silent) showToast("Location Detected", `Location set to ${locStr}`, "success");
          return;
        }
      }
    } catch (e2) {}
  }
  updateStoreLocation("Jodhpur, Rajasthan");
}

// ==========================================================================
// 3. Indian Rupee & Formatting Helpers
// ==========================================================================

function formatINR(amount) {
  const num = Number(amount) || 0;
  return '₹' + num.toLocaleString('en-IN', {
    maximumFractionDigits: 2,
    minimumFractionDigits: 0
  });
}

function formatINRWithDecimals(amount) {
  const num = Number(amount) || 0;
  return '₹' + num.toLocaleString('en-IN', {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2
  });
}

// Show Toast feedback
function showToast(title, message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `kirana-toast ${type}`;
  toast.innerHTML = `
    <div style="font-size: 1.25rem;">
      ${type === 'success' ? '✅' : type === 'danger' ? '❌' : type === 'warning' ? '⚠️' : 'ℹ️'}
    </div>
    <div class="toast-text">
      <h5>${title}</h5>
      <p>${message}</p>
    </div>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// ==========================================================================
// 4. Navigation & Layout Controller
// ==========================================================================

function navigateView(viewName) {
  State.activeView = viewName;

  // Update Nav links
  document.querySelectorAll('.nav-item').forEach(item => {
    if (item.dataset.view === viewName) {
      item.classList.add('active');
    } else {
      item.classList.remove('active');
    }
  });

  // Update Section visibility
  document.querySelectorAll('.page-view').forEach(view => {
    if (view.id === `view-${viewName}`) {
      view.classList.add('active');
    } else {
      view.classList.remove('active');
    }
  });

  // Update Breadcrumbs
  const breadcrumbCurrent = document.getElementById('breadcrumbCurrent');
  const viewTitles = {
    'overview': 'Store Pulse & Overview',
    'products': 'Product Catalog & Inventory',
    'sales': 'Quick POS Billing & Sales',
    'analytics': 'Analytics & Demand Trends',
    'wholesaler': 'Wholesaler Network & B2B Pool',
    'ai-assistant': 'AI Copilot Prototype (Vision & Voice)'
  };
  if (breadcrumbCurrent) {
    breadcrumbCurrent.textContent = viewTitles[viewName] || 'Dashboard';
  }

  // Trigger relevant view renderers
  if (viewName === 'overview') {
    renderOverview();
  } else if (viewName === 'products') {
    renderProductsTable();
  } else if (viewName === 'sales') {
    renderPOS();
  } else if (viewName === 'analytics') {
    renderAnalytics();
  } else if (viewName === 'wholesaler') {
    renderWholesalerNetwork();
  } else if (viewName === 'ai-assistant') {
    initAIAssistant();
  }

  // Close mobile sidebar if open
  const sidebar = document.getElementById('appSidebar');
  if (sidebar && sidebar.classList.contains('open')) {
    sidebar.classList.remove('open');
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ==========================================================================
// 5. Overview Dashboard Logic
// ==========================================================================

function renderOverview() {
  // 1. Calculate KPI Metrics
  const totalProducts = State.products.length;
  const totalInventoryValue = State.products.reduce((acc, p) => acc + (p.stock * p.sellingPrice), 0);
  const totalCostValue = State.products.reduce((acc, p) => acc + (p.stock * p.costPrice), 0);
  const potentialMargin = totalInventoryValue > 0 ? (((totalInventoryValue - totalCostValue) / totalInventoryValue) * 100).toFixed(1) : 0;
  
  // Calculate today's sales
  const todayTotalSales = State.sales.reduce((acc, s) => acc + s.total, 0);
  const lowStockProducts = State.products.filter(p => p.stock <= p.reorderLevel);

  // Update KPI DOM
  const kpiProducts = document.getElementById('kpiTotalProducts');
  if (kpiProducts) kpiProducts.textContent = `${totalProducts} SKUs`;

  const kpiInvValue = document.getElementById('kpiInventoryValue');
  if (kpiInvValue) kpiInvValue.textContent = formatINR(totalInventoryValue);

  const kpiInvMargin = document.getElementById('kpiInventoryMargin');
  if (kpiInvMargin) kpiInvMargin.textContent = `+${potentialMargin}% margin`;

  const kpiSalesToday = document.getElementById('kpiSalesToday');
  if (kpiSalesToday) kpiSalesToday.textContent = formatINR(todayTotalSales);

  const kpiSalesCount = document.getElementById('kpiSalesCount');
  if (kpiSalesCount) kpiSalesCount.textContent = `${State.sales.length} Bills today`;

  const kpiLowStock = document.getElementById('kpiLowStock');
  if (kpiLowStock) kpiLowStock.textContent = `${lowStockProducts.length} Items`;

  // Render Low Stock Alert List in Overview
  const alertListContainer = document.getElementById('overviewLowStockList');
  if (alertListContainer) {
    if (lowStockProducts.length === 0) {
      alertListContainer.innerHTML = `
        <div style="text-align: center; padding: 2rem; color: var(--slate-400);">
          <div style="font-size: 2rem; margin-bottom: 0.5rem;">🎉</div>
          <p style="font-weight: 600;">All products have healthy stock levels!</p>
        </div>
      `;
    } else {
      alertListContainer.innerHTML = lowStockProducts.slice(0, 4).map(p => `
        <div class="stock-alert-card">
          <div class="stock-alert-left">
            <div class="product-avatar-tiny">${p.emoji || '📦'}</div>
            <div class="stock-alert-info">
              <h4>${p.name}</h4>
              <p>Current: <strong style="color: var(--danger-600);">${p.stock} ${p.unit}</strong> • Reorder at: ${p.reorderLevel}</p>
            </div>
          </div>
          <div class="stock-alert-action">
            <button class="btn-sm-restock" onclick="quickRestockProduct('${p.id}')">+ Reorder</button>
          </div>
        </div>
      `).join('');
    }
  }

  // Render Recent Sales Table
  const recentSalesTable = document.getElementById('overviewRecentSalesBody');
  if (recentSalesTable) {
    recentSalesTable.innerHTML = State.sales.slice(0, 5).map(sale => {
      const itemsSummary = sale.items.map(i => `${i.qty}x ${i.name}`).join(', ');
      const paymentClass = sale.paymentMode.toLowerCase();
      return `
        <tr>
          <td>
            <strong style="color: var(--slate-900); font-family: var(--font-mono);">${sale.id}</strong>
            <div style="font-size: 0.72rem; color: var(--slate-400);">${sale.time}</div>
          </td>
          <td>
            <div style="font-weight: 600; color: var(--slate-800);">${sale.customer}</div>
            <div style="font-size: 0.74rem; color: var(--slate-500); max-width: 240px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
              ${itemsSummary}
            </div>
          </td>
          <td>
            <span class="payment-tag ${paymentClass}">${sale.paymentMode}</span>
          </td>
          <td style="font-weight: 800; color: var(--slate-900); text-align: right;">
            ${formatINRWithDecimals(sale.total)}
          </td>
          <td style="text-align: center;">
            <button class="btn-icon-cell" title="View Cash Memo" onclick="viewSaleReceipt('${sale.id}')">
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/></svg>
            </button>
          </td>
        </tr>
      `;
    }).join('');
  }

  // Initialize or update Overview Charts
  initOverviewCharts();
}

function initOverviewCharts() {
  if (typeof Chart === 'undefined') return;

  // 1. Hourly Sales Chart
  const salesCanvas = document.getElementById('hourlySalesChart');
  if (salesCanvas) {
    if (State.charts.hourlySales) {
      State.charts.hourlySales.destroy();
    }
    const ctx = salesCanvas.getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 250);
    gradient.addColorStop(0, 'rgba(37, 99, 235, 0.25)');
    gradient.addColorStop(1, 'rgba(37, 99, 235, 0.0)');

    State.charts.hourlySales = new Chart(ctx, {
      type: 'line',
      data: {
        labels: ['8 AM', '10 AM', '12 PM', '2 PM', '4 PM', '6 PM', '8 PM', '9 PM'],
        datasets: [
          {
            label: "Today's Sales (₹)",
            data: [1200, 3100, 5400, 7200, 10800, 14200, 17800, 18420],
            borderColor: '#2563eb',
            backgroundColor: gradient,
            borderWidth: 3,
            fill: true,
            tension: 0.35,
            pointBackgroundColor: '#1d4ed8',
            pointRadius: 4,
            pointHoverRadius: 6
          },
          {
            label: "Yesterday (₹)",
            data: [900, 2400, 4800, 6500, 9200, 12600, 15100, 16200],
            borderColor: '#94a3b8',
            borderWidth: 2,
            borderDash: [5, 5],
            fill: false,
            tension: 0.35,
            pointRadius: 0
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'top',
            labels: {
              font: { family: 'Plus Jakarta Sans', weight: '600', size: 11 },
              boxWidth: 12
            }
          },
          tooltip: {
            callbacks: {
              label: context => `${context.dataset.label}: ₹${context.parsed.y.toLocaleString('en-IN')}`
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: '#f1f5f9' },
            ticks: {
              callback: value => '₹' + (value >= 1000 ? (value / 1000) + 'k' : value),
              font: { family: 'Plus Jakarta Sans', size: 10 }
            }
          },
          x: {
            grid: { display: false },
            ticks: { font: { family: 'Plus Jakarta Sans', size: 10 } }
          }
        }
      }
    });
  }

  // 2. Category Doughnut Chart
  const categoryCanvas = document.getElementById('categoryDoughnutChart');
  if (categoryCanvas) {
    if (State.charts.categoryDoughnut) {
      State.charts.categoryDoughnut.destroy();
    }
    
    // Group inventory value by category
    const catMap = {};
    State.products.forEach(p => {
      catMap[p.category] = (catMap[p.category] || 0) + (p.stock * p.sellingPrice);
    });

    const labels = Object.keys(catMap);
    const dataValues = Object.values(catMap);

    const ctxCat = categoryCanvas.getContext('2d');
    State.charts.categoryDoughnut = new Chart(ctxCat, {
      type: 'doughnut',
      data: {
        labels: labels,
        datasets: [{
          data: dataValues,
          backgroundColor: [
            '#2563eb', // Blue - Staples
            '#f59e0b', // Amber - Edible Oils
            '#10b981', // Emerald - Dairy
            '#8b5cf6', // Purple - Snacks
            '#ef4444', // Red - Spices
            '#06b6d4'  // Cyan - Personal Care
          ],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              font: { family: 'Plus Jakarta Sans', size: 10, weight: '600' },
              boxWidth: 10,
              padding: 8
            }
          },
          tooltip: {
            callbacks: {
              label: context => ` ${context.label}: ₹${context.parsed.toLocaleString('en-IN')}`
            }
          }
        }
      }
    });
  }
}

// Quick restock action from overview
function quickRestockProduct(productId) {
  const p = State.products.find(item => item.id === productId);
  if (!p) return;
  p.stock += 10;
  saveProducts();
  showToast("Restocked Product", `Added +10 ${p.unit} of ${p.name}`, "success");
  renderOverview();
  renderProductsTable();
}

// ==========================================================================
// 6. Products Page Logic (Search, Filter, Add, Edit, Delete, Stock Controls)
// ==========================================================================

function renderProductsTable() {
  const tbody = document.getElementById('productsTableBody');
  if (!tbody) return;

  // Filter & Search
  let filtered = [...State.products];

  // 1. Text Search (name, SKU, barcode, supplier)
  if (State.productSearchTerm.trim()) {
    const q = State.productSearchTerm.toLowerCase();
    filtered = filtered.filter(p =>
      p.name.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q) ||
      p.barcode.includes(q) ||
      p.supplier.toLowerCase().includes(q)
    );
  }

  // 2. Category Filter
  if (State.categoryFilter !== 'ALL') {
    filtered = filtered.filter(p => p.category === State.categoryFilter);
  }

  // 3. Stock Level Filter
  if (State.stockStatusFilter === 'LOW') {
    filtered = filtered.filter(p => p.stock <= p.reorderLevel && p.stock > 0);
  } else if (State.stockStatusFilter === 'OUT') {
    filtered = filtered.filter(p => p.stock === 0);
  } else if (State.stockStatusFilter === 'HEALTHY') {
    filtered = filtered.filter(p => p.stock > p.reorderLevel);
  }

  // 4. Sorting
  if (State.productSortBy === 'price-low') {
    filtered.sort((a, b) => a.sellingPrice - b.sellingPrice);
  } else if (State.productSortBy === 'price-high') {
    filtered.sort((a, b) => b.sellingPrice - a.sellingPrice);
  } else if (State.productSortBy === 'stock-low') {
    filtered.sort((a, b) => a.stock - b.stock);
  } else {
    filtered.sort((a, b) => a.name.localeCompare(b.name));
  }

  // Product Count Tag
  const countBadge = document.getElementById('productsCountDisplay');
  if (countBadge) {
    countBadge.textContent = `Showing ${filtered.length} of ${State.products.length} Products`;
  }

  if (filtered.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align: center; padding: 3rem 1rem; color: var(--slate-400);">
          <div style="font-size: 2.25rem; margin-bottom: 0.5rem;">🔍</div>
          <p style="font-weight: 700; font-size: 1rem; color: var(--slate-700);">No products found matching your filter</p>
          <p style="font-size: 0.8rem; margin-top: 0.25rem;">Try clearing search or changing the category filter.</p>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = filtered.map(p => {
    const marginPct = (((p.sellingPrice - p.costPrice) / p.sellingPrice) * 100).toFixed(0);
    const isLow = p.stock <= p.reorderLevel && p.stock > 0;
    const isOut = p.stock === 0;

    let stockBadge = '<span class="status-pill in-stock">● In Stock</span>';
    if (isOut) {
      stockBadge = '<span class="status-pill out-of-stock">● Out of Stock</span>';
    } else if (isLow) {
      stockBadge = '<span class="status-pill low-stock">⚠️ Low Stock</span>';
    }

    return `
      <tr>
        <td>
          <div class="product-cell-group">
            <div class="product-avatar-tiny">${p.emoji || '📦'}</div>
            <div>
              <div class="product-name-title">${p.name}</div>
              <div class="product-sku-sub">${p.packSize || ''} • ${p.sku}</div>
            </div>
          </div>
        </td>
        <td>
          <span class="status-pill category">${p.category}</span>
        </td>
        <td>
          <div style="font-weight: 700; color: var(--slate-900);">${formatINRWithDecimals(p.sellingPrice)}</div>
          <div style="font-size: 0.72rem; color: var(--slate-500);">Cost: ${formatINRWithDecimals(p.costPrice)} (+${marginPct}%)</div>
        </td>
        <td>
          <div class="stock-stepper">
            <button class="btn-step" onclick="quickAdjustProductStock('${p.id}', -1)" title="Reduce 1">-</button>
            <span class="stock-qty-text" style="${isOut ? 'color: var(--danger-600);' : isLow ? 'color: var(--warning-600);' : ''}">${p.stock}</span>
            <button class="btn-step" onclick="quickAdjustProductStock('${p.id}', 1)" title="Add 1">+</button>
          </div>
          <div style="font-size: 0.68rem; color: var(--slate-400); margin-top: 2px;">${p.unit}</div>
        </td>
        <td>
          <div style="font-size: 0.85rem; font-weight: 600; color: var(--slate-600);">${p.reorderLevel} ${p.unit}</div>
        </td>
        <td>
          ${stockBadge}
        </td>
        <td style="font-size: 0.78rem; color: var(--slate-600);">
          ${p.supplier}
        </td>
        <td>
          <div class="table-actions">
            <button class="btn-icon-cell" title="Edit Product" onclick="openEditProductModal('${p.id}')">
              <svg width="15" height="15" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
            </button>
            <button class="btn-icon-cell delete" title="Delete Product" onclick="confirmDeleteProduct('${p.id}')">
              <svg width="15" height="15" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

function quickAdjustProductStock(productId, delta) {
  const p = State.products.find(item => item.id === productId);
  if (!p) return;
  const newStock = Math.max(0, p.stock + delta);
  p.stock = newStock;
  saveProducts();
  renderProductsTable();
  // Also refresh overview numbers
  renderOverview();
}

// Add/Edit Product Modal Handlers
let editingProductId = null;

function openAddProductModal() {
  editingProductId = null;
  document.getElementById('productModalTitle').textContent = 'Add New Product to Kirana Inventory';
  document.getElementById('productForm').reset();
  document.getElementById('prodId').value = '';
  document.getElementById('productModalBackdrop').classList.add('active');
}

function openEditProductModal(productId) {
  const p = State.products.find(item => item.id === productId);
  if (!p) return;
  editingProductId = productId;
  document.getElementById('productModalTitle').textContent = 'Edit Product Details';
  
  document.getElementById('prodId').value = p.id;
  document.getElementById('prodName').value = p.name;
  document.getElementById('prodPackSize').value = p.packSize || '';
  document.getElementById('prodCategory').value = p.category;
  document.getElementById('prodSku').value = p.sku;
  document.getElementById('prodBarcode').value = p.barcode || '';
  document.getElementById('prodCostPrice').value = p.costPrice;
  document.getElementById('prodSellingPrice').value = p.sellingPrice;
  document.getElementById('prodStock').value = p.stock;
  document.getElementById('prodUnit').value = p.unit;
  document.getElementById('prodReorderLevel').value = p.reorderLevel;
  document.getElementById('prodSupplier').value = p.supplier;
  
  document.getElementById('productModalBackdrop').classList.add('active');
}

function closeProductModal() {
  document.getElementById('productModalBackdrop').classList.remove('active');
}

function saveProductForm(e) {
  e.preventDefault();
  const name = document.getElementById('prodName').value.trim();
  const packSize = document.getElementById('prodPackSize').value.trim();
  const category = document.getElementById('prodCategory').value;
  const sku = document.getElementById('prodSku').value.trim() || `SKU-${Date.now().toString().slice(-4)}`;
  const barcode = document.getElementById('prodBarcode').value.trim() || '890' + Math.floor(1000000000 + Math.random() * 9000000000);
  const costPrice = parseFloat(document.getElementById('prodCostPrice').value) || 0;
  const sellingPrice = parseFloat(document.getElementById('prodSellingPrice').value) || 0;
  const stock = parseInt(document.getElementById('prodStock').value) || 0;
  const unit = document.getElementById('prodUnit').value.trim() || 'Unit';
  const reorderLevel = parseInt(document.getElementById('prodReorderLevel').value) || 10;
  const supplier = document.getElementById('prodSupplier').value.trim() || 'Local Pune Wholesaler';

  if (!name || sellingPrice <= 0) {
    showToast("Validation Error", "Please provide a valid product name and selling price.", "danger");
    return;
  }

  // Emoji picker based on category
  const categoryEmojis = {
    'Staples & Grains': '🌾',
    'Edible Oils': '🌻',
    'Dairy & Bakery': '🧈',
    'Snacks & Beverages': '🍪',
    'Spices & Masalas': '🌶️',
    'Personal & Home Care': '🧼'
  };

  if (editingProductId) {
    // Update existing
    const p = State.products.find(item => item.id === editingProductId);
    if (p) {
      p.name = name;
      p.packSize = packSize;
      p.category = category;
      p.sku = sku;
      p.barcode = barcode;
      p.costPrice = costPrice;
      p.sellingPrice = sellingPrice;
      p.stock = stock;
      p.unit = unit;
      p.reorderLevel = reorderLevel;
      p.supplier = supplier;
      showToast("Product Updated", `${name} details updated successfully.`, "success");
    }
  } else {
    // Create new
    const newProduct = {
      id: `PRD-${(State.products.length + 1).toString().padStart(3, '0')}`,
      name,
      packSize,
      category,
      sku,
      barcode,
      costPrice,
      sellingPrice,
      stock,
      unit,
      reorderLevel,
      supplier,
      emoji: categoryEmojis[category] || '📦'
    };
    State.products.unshift(newProduct);
    showToast("Product Created", `${name} added to inventory.`, "success");
  }

  saveProducts();
  closeProductModal();
  renderProductsTable();
  renderOverview();
}

function confirmDeleteProduct(productId) {
  const p = State.products.find(item => item.id === productId);
  if (!p) return;
  if (confirm(`Are you sure you want to delete "${p.name}" from your catalog?`)) {
    State.products = State.products.filter(item => item.id !== productId);
    saveProducts();
    showToast("Product Deleted", `${p.name} removed from catalog.`, "warning");
    renderProductsTable();
    renderOverview();
  }
}

// Export Product Catalog to CSV
function exportProductsToCSV() {
  const headers = ["ID", "Name", "Pack Size", "Category", "SKU", "Barcode", "Cost Price (INR)", "Selling Price (INR)", "Stock", "Unit", "Reorder Level", "Supplier"];
  const rows = State.products.map(p => [
    p.id,
    `"${p.name.replace(/"/g, '""')}"`,
    `"${p.packSize || ''}"`,
    `"${p.category}"`,
    p.sku,
    p.barcode,
    p.costPrice,
    p.sellingPrice,
    p.stock,
    p.unit,
    p.reorderLevel,
    `"${p.supplier}"`
  ]);

  const csvContent = "data:text/csv;charset=utf-8," + [headers.join(','), ...rows.map(e => e.join(','))].join('\n');
  const encodedUri = encodeURI(csvContent);
  const link = document.createElement("a");
  link.setAttribute("href", encodedUri);
  link.setAttribute("download", `Kirana_Inventory_${new Date().toISOString().slice(0, 10)}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  showToast("CSV Exported", "Inventory catalog exported successfully.", "success");
}

// ==========================================================================
// 7. Quick Billing & Sales (Point of Sale - POS)
// ==========================================================================

let posSearchQuery = '';
let posCategoryFilter = 'ALL';

function renderPOS() {
  renderPOSCatalog();
  renderPOSCart();
}

function renderPOSCatalog() {
  const grid = document.getElementById('posCatalogGrid');
  if (!grid) return;

  let list = [...State.products];

  if (posSearchQuery.trim()) {
    const q = posSearchQuery.toLowerCase();
    list = list.filter(p =>
      p.name.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q) ||
      p.barcode.includes(q)
    );
  }

  if (posCategoryFilter !== 'ALL') {
    list = list.filter(p => p.category === posCategoryFilter);
  }

  if (list.length === 0) {
    grid.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 2.5rem; color: var(--slate-400);">
        <p style="font-weight: 700;">No items found in catalog</p>
      </div>
    `;
    return;
  }

  grid.innerHTML = list.map(p => {
    const isOut = p.stock === 0;
    const isLow = p.stock <= p.reorderLevel && p.stock > 0;
    return `
      <div class="pos-product-item" onclick="addItemToPOSCart('${p.id}')">
        <div>
          <div class="pos-item-cat">${p.category}</div>
          <div class="pos-item-title">${p.emoji || '📦'} ${p.name}</div>
        </div>
        <div class="pos-item-footer">
          <div class="pos-item-price">${formatINRWithDecimals(p.sellingPrice)}</div>
          <div class="pos-item-stock ${isOut ? 'low' : isLow ? 'low' : ''}">
            ${isOut ? 'Out of Stock' : `${p.stock} in stock`}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function simulateBarcodeScan() {
  const inStockProducts = State.products.filter(p => p.stock > 0);
  if (inStockProducts.length === 0) {
    showToast("No Stock", "No products available to scan.", "warning");
    return;
  }
  const randomProduct = inStockProducts[Math.floor(Math.random() * inStockProducts.length)];
  addItemToPOSCart(randomProduct.id);
  showToast("Barcode Scanned! 🎯", `${randomProduct.name} (${randomProduct.barcode}) added to bill.`, "success");
}

function addItemToPOSCart(productId) {
  const p = State.products.find(item => item.id === productId);
  if (!p) return;

  if (p.stock <= 0) {
    showToast("Item Out of Stock", `${p.name} is currently out of stock.`, "warning");
    return;
  }

  const existing = State.cart.find(c => c.productId === productId);
  if (existing) {
    if (existing.qty + 1 > p.stock) {
      showToast("Stock Limit Reached", `Only ${p.stock} units available in inventory.`, "warning");
      return;
    }
    existing.qty += 1;
  } else {
    State.cart.push({
      productId: p.id,
      name: p.name,
      price: p.sellingPrice,
      unit: p.unit,
      qty: 1
    });
  }

  renderPOSCart();
}

function updatePOSCartQty(productId, delta) {
  const item = State.cart.find(c => c.productId === productId);
  if (!item) return;
  const p = State.products.find(prod => prod.id === productId);

  item.qty += delta;
  if (p && item.qty > p.stock) {
    item.qty = p.stock;
    showToast("Stock Limit", `Cannot add more than ${p.stock} units.`, "warning");
  }

  if (item.qty <= 0) {
    State.cart = State.cart.filter(c => c.productId !== productId);
  }

  renderPOSCart();
}

function removePOSCartItem(productId) {
  State.cart = State.cart.filter(c => c.productId !== productId);
  renderPOSCart();
}

function clearPOSCart() {
  State.cart = [];
  renderPOSCart();
}

function renderPOSCart() {
  const container = document.getElementById('posCartItemsContainer');
  const subtotalEl = document.getElementById('posCartSubtotal');
  const grandTotalEl = document.getElementById('posCartGrandTotal');
  const countBadge = document.getElementById('posCartItemCount');
  const completeBtn = document.getElementById('btnCompleteSale');

  if (!container) return;

  if (State.cart.length === 0) {
    container.innerHTML = `
      <div class="cart-empty-state">
        <svg width="40" height="40" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z"/></svg>
        <p>Current Bill is Empty</p>
        <span style="font-size: 0.74rem;">Click any item on the left or scan barcode to add</span>
      </div>
    `;
    if (subtotalEl) subtotalEl.textContent = formatINR(0);
    if (grandTotalEl) grandTotalEl.textContent = formatINR(0);
    if (countBadge) countBadge.textContent = '0 items';
    if (completeBtn) completeBtn.disabled = true;
    return;
  }

  let totalAmount = 0;
  let totalUnits = 0;

  container.innerHTML = State.cart.map(item => {
    const itemTotal = item.qty * item.price;
    totalAmount += itemTotal;
    totalUnits += item.qty;

    return `
      <div class="cart-row">
        <div class="cart-row-details">
          <div class="cart-row-name">${item.name}</div>
          <div class="cart-row-rate">${formatINRWithDecimals(item.price)} each</div>
        </div>
        <div class="cart-row-controls">
          <button class="cart-qty-btn" onclick="updatePOSCartQty('${item.productId}', -1)">-</button>
          <span class="cart-qty-num">${item.qty}</span>
          <button class="cart-qty-btn" onclick="updatePOSCartQty('${item.productId}', 1)">+</button>
        </div>
        <div class="cart-row-total">${formatINRWithDecimals(itemTotal)}</div>
        <button class="cart-delete-item" onclick="removePOSCartItem('${item.productId}')" title="Remove">✕</button>
      </div>
    `;
  }).join('');

  if (subtotalEl) subtotalEl.textContent = formatINRWithDecimals(totalAmount);
  if (grandTotalEl) grandTotalEl.textContent = formatINRWithDecimals(totalAmount);
  if (countBadge) countBadge.textContent = `${totalUnits} items (${State.cart.length} SKUs)`;
  if (completeBtn) completeBtn.disabled = false;
}

function setPOSPaymentMode(mode) {
  State.cartPaymentMode = mode;
  document.querySelectorAll('.btn-payment-option').forEach(btn => {
    if (btn.dataset.mode === mode) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
}

function completeSaleTransaction() {
  if (State.cart.length === 0) return;

  const custNameInput = document.getElementById('posCustomerName');
  const custName = (custNameInput && custNameInput.value.trim()) || "Counter Customer";

  const total = State.cart.reduce((acc, item) => acc + (item.qty * item.price), 0);
  const newInvoiceId = `INV-2026-${Math.floor(1050 + Math.random() * 8900)}`;

  // Deduct stock
  State.cart.forEach(cartItem => {
    const prod = State.products.find(p => p.id === cartItem.productId);
    if (prod) {
      prod.stock = Math.max(0, prod.stock - cartItem.qty);
    }
  });

  // Record Sale
  const saleRecord = {
    id: newInvoiceId,
    time: "Just now",
    date: new Date().toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }),
    customer: custName,
    items: State.cart.map(c => ({ name: c.name, qty: c.qty, price: c.price })),
    total: total,
    paymentMode: State.cartPaymentMode
  };

  State.sales.unshift(saleRecord);
  saveProducts();
  saveSales();

  // Show Cash Memo / Receipt Modal
  renderSaleReceiptModal(saleRecord);

  // Clear Cart
  State.cart = [];
  if (custNameInput) custNameInput.value = '';
  const custPhoneInput = document.getElementById('posCustomerPhone');
  if (custPhoneInput) custPhoneInput.value = '';

  renderPOSCart();
  renderPOSCatalog();
  renderOverview();

  showToast("Sale Recorded", `Bill ${newInvoiceId} of ${formatINR(total)} completed via ${saleRecord.paymentMode}!`, "success");
}

function renderSaleReceiptModal(sale) {
  const container = document.getElementById('receiptPrintContent');
  if (!container) return;

  const itemsHtml = sale.items.map(item => `
    <tr>
      <td style="padding: 4px 0;">${item.name}</td>
      <td style="text-align: center;">${item.qty}</td>
      <td style="text-align: right;">${formatINRWithDecimals(item.price)}</td>
      <td style="text-align: right; font-weight: 700;">${formatINRWithDecimals(item.qty * item.price)}</td>
    </tr>
  `).join('');

  container.innerHTML = `
    <div class="receipt-header">
      <div class="receipt-store-title">${State.store.name || 'Lakshmi Kirana & General Store'}</div>
      <div style="font-size: 0.72rem; color: #555;">Main Road, ${State.store.location}</div>
      <div style="font-size: 0.72rem; color: #555;">GSTIN: 27AABCL1234F1Z9 • Ph: +91 98230 11223</div>
      <div style="margin-top: 6px; font-weight: 700; font-size: 0.85rem;">TAX INVOICE / CASH MEMO</div>
    </div>
    
    <div style="display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 8px;">
      <div><strong>Invoice:</strong> ${sale.id}</div>
      <div><strong>Date:</strong> ${sale.date}</div>
    </div>
    <div style="font-size: 0.75rem; margin-bottom: 12px;">
      <strong>Customer:</strong> ${sale.customer}
    </div>

    <table style="width: 100%; border-collapse: collapse; font-size: 0.78rem; border-top: 1px dashed #666; border-bottom: 1px dashed #666; margin-bottom: 10px;">
      <thead>
        <tr style="border-bottom: 1px dashed #888;">
          <th style="text-align: left; padding: 4px 0;">Item</th>
          <th style="text-align: center;">Qty</th>
          <th style="text-align: right;">Rate</th>
          <th style="text-align: right;">Amount</th>
        </tr>
      </thead>
      <tbody>
        ${itemsHtml}
      </tbody>
    </table>

    <div style="display: flex; justify-content: space-between; font-size: 1rem; font-weight: 800; padding: 6px 0; border-bottom: 1px dashed #666; margin-bottom: 12px;">
      <span>GRAND TOTAL:</span>
      <span>${formatINRWithDecimals(sale.total)}</span>
    </div>

    <div style="display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 15px;">
      <div><strong>Payment Mode:</strong> ${sale.paymentMode}</div>
      <div><strong>Status:</strong> PAID ✅</div>
    </div>

    <div style="text-align: center; font-size: 0.7rem; color: #666;">
      <div>Thank you for shopping at Lakshmi Kirana! 🛍️</div>
      <div>For UPI or digital copy, visit: kirana.vyapar.ai/bills</div>
    </div>
  `;

  document.getElementById('receiptModalBackdrop').classList.add('active');
}

function viewSaleReceipt(saleId) {
  const sale = State.sales.find(s => s.id === saleId);
  if (!sale) return;
  renderSaleReceiptModal(sale);
}

function closeReceiptModal() {
  document.getElementById('receiptModalBackdrop').classList.remove('active');
}

function printReceipt() {
  window.print();
}

// ==========================================================================
// 8. Analytics & Demand Insights
// ==========================================================================

function renderAnalytics() {
  // Best selling products leaderboard calculation
  const productSalesMap = {};
  State.sales.forEach(s => {
    s.items.forEach(item => {
      if (!productSalesMap[item.name]) {
        productSalesMap[item.name] = { qty: 0, revenue: 0 };
      }
      productSalesMap[item.name].qty += item.qty;
      productSalesMap[item.name].revenue += item.qty * item.price;
    });
  });

  const sortedLeaderboard = Object.entries(productSalesMap)
    .sort((a, b) => b[1].revenue - a[1].revenue)
    .slice(0, 5);

  const bestsellersContainer = document.getElementById('analyticsBestsellersList');
  if (bestsellersContainer) {
    bestsellersContainer.innerHTML = sortedLeaderboard.map(([name, data], idx) => `
      <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.75rem 0; border-bottom: 1px solid var(--slate-100);">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
          <div style="width: 26px; height: 26px; border-radius: 50%; background: ${idx === 0 ? '#fef3c7' : '#f1f5f9'}; color: ${idx === 0 ? '#b45309' : '#64748b'}; font-weight: 800; font-size: 0.75rem; display: flex; align-items: center; justify-content: center;">
            #${idx + 1}
          </div>
          <div>
            <div style="font-size: 0.85rem; font-weight: 700; color: var(--slate-900);">${name}</div>
            <div style="font-size: 0.72rem; color: var(--slate-500);">${data.qty} units sold</div>
          </div>
        </div>
        <div style="text-align: right;">
          <div style="font-weight: 800; color: var(--slate-900); font-size: 0.9rem;">${formatINRWithDecimals(data.revenue)}</div>
          <div style="font-size: 0.68rem; color: var(--success-600); font-weight: 700;">High Velocity</div>
        </div>
      </div>
    `).join('');
  }

  // Analytics Charts
  if (typeof Chart === 'undefined') return;

  // 1. Weekly Trends Combo Chart
  const weeklyCanvas = document.getElementById('weeklyTrendsChart');
  if (weeklyCanvas) {
    if (State.charts.weeklyTrends) State.charts.weeklyTrends.destroy();
    const ctx = weeklyCanvas.getContext('2d');
    State.charts.weeklyTrends = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Thu (8 Oct)', 'Fri (9 Oct)', 'Sat (10 Oct)', 'Sun (11 Oct)', 'Mon (12 Oct)', 'Tue (13 Oct)', 'Today (14 Oct)'],
        datasets: [
          {
            type: 'bar',
            label: 'Sales Revenue (₹)',
            data: [14200, 16800, 24500, 26800, 15400, 16200, 18420],
            backgroundColor: '#3b82f6',
            borderRadius: 6
          },
          {
            type: 'line',
            label: 'Estimated Profit Margin (₹)',
            data: [2800, 3400, 5200, 5800, 3100, 3350, 3850],
            borderColor: '#10b981',
            borderWidth: 3,
            pointBackgroundColor: '#10b981',
            tension: 0.3
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'top', labels: { font: { family: 'Plus Jakarta Sans', weight: '600' } } }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: v => '₹' + (v >= 1000 ? (v / 1000) + 'k' : v)
            }
          }
        }
      }
    });
  }

  // 2. Margin Bar Chart
  const marginCanvas = document.getElementById('marginBarChart');
  if (marginCanvas) {
    if (State.charts.marginBar) State.charts.marginBar.destroy();
    const ctx = marginCanvas.getContext('2d');
    State.charts.marginBar = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Staples', 'Edible Oils', 'Dairy', 'Snacks', 'Spices', 'Personal Care'],
        datasets: [{
          label: 'Average Gross Margin (%)',
          data: [14.5, 12.8, 11.2, 18.4, 21.5, 19.8],
          backgroundColor: ['#2563eb', '#f59e0b', '#10b981', '#8b5cf6', '#ef4444', '#06b6d4'],
          borderRadius: 4
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: c => ` Gross Margin: ${c.parsed.x}%`
            }
          }
        },
        scales: {
          x: {
            ticks: { callback: v => v + '%' }
          }
        }
      }
    });
  }
}

// ==========================================================================
// 9. Wholesaler Network & B2B Restocking Logic
// ==========================================================================

function renderWholesalerNetwork() {
  // 1. Group Buying Pools
  const poolContainer = document.getElementById('wholesalerPoolCardsContainer');
  if (poolContainer) {
    poolContainer.innerHTML = WHOLESALER_POOLS.map(pool => {
      const pct = Math.min(100, Math.round((pool.currentQty / pool.targetQty) * 100));
      return `
        <div class="pool-card">
          <div>
            <div class="pool-badge">🤝 Community Demand Pool</div>
            <div class="pool-item-name">${pool.product}</div>
            <div class="pool-meta-text">Cluster: ${pool.cluster} • ${pool.participatingStores} Kiranas participating</div>
            
            <div class="progress-track">
              <div class="progress-fill" style="width: ${pct}%;"></div>
            </div>
            <div class="progress-labels">
              <span>${pool.currentQty} / ${pool.targetQty} ${pool.unit}</span>
              <span style="color: var(--primary-700);">${pct}% Filled</span>
            </div>

            <div style="background: var(--slate-50); border-radius: var(--radius-sm); padding: 0.65rem; font-size: 0.74rem; color: var(--slate-700); margin-bottom: 1rem;">
              <div><strong>Discount Tier:</strong> <span style="color: var(--success-700); font-weight: 700;">${pool.discountTier}</span></div>
              <div><strong>Est. Savings for Store:</strong> ${formatINR(pool.estSavings)}</div>
              <div style="font-size: 0.68rem; color: var(--slate-400); margin-top: 3px;">Fulfillment by: ${pool.wholesaler}</div>
            </div>
          </div>

          <button class="btn-join-pool" onclick="joinWholesalePool('${pool.id}')">
            + Add Our Store Order (${pool.unit === 'Tins' ? '2 Tins' : '50 ' + pool.unit})
          </button>
        </div>
      `;
    }).join('');
  }

  // 2. Retailer Stock Shortage Aggregator
  const shortageTable = document.getElementById('wholesalerShortageTableBody');
  if (shortageTable) {
    const lowStock = State.products.filter(p => p.stock <= p.reorderLevel);
    if (lowStock.length === 0) {
      shortageTable.innerHTML = `
        <tr>
          <td colspan="6" style="text-align: center; padding: 2rem; color: var(--slate-400);">
            No store stock shortages right now!
          </td>
        </tr>
      `;
    } else {
      shortageTable.innerHTML = lowStock.map(p => {
        const suggestedReorder = p.reorderLevel * 2;
        const estCost = suggestedReorder * p.costPrice;
        return `
          <tr>
            <td>
              <input type="checkbox" checked class="shortage-check" data-id="${p.id}">
            </td>
            <td>
              <strong>${p.name}</strong>
              <div style="font-size: 0.72rem; color: var(--slate-400);">${p.sku}</div>
            </td>
            <td>
              <span style="color: var(--danger-600); font-weight: 700;">${p.stock} ${p.unit}</span>
            </td>
            <td>${p.reorderLevel} ${p.unit}</td>
            <td>
              <strong style="color: var(--primary-700);">${suggestedReorder} ${p.unit}</strong>
            </td>
            <td>
              <div style="font-weight: 700;">${formatINRWithDecimals(estCost)}</div>
              <div style="font-size: 0.7rem; color: var(--slate-500);">${p.supplier}</div>
            </td>
          </tr>
        `;
      }).join('');
    }
  }

  // 3. Wholesaler Directory
  const dirContainer = document.getElementById('wholesalerDirectoryContainer');
  if (dirContainer) {
    dirContainer.innerHTML = WHOLESALERS_DIRECTORY.map(ws => `
      <div class="directory-card">
        <div class="directory-header">
          <div class="directory-icon">🏢</div>
          <div>
            <div class="directory-name">${ws.name}</div>
            <div class="directory-type">${ws.type}</div>
          </div>
        </div>
        <div class="directory-specs">
          <div><strong>Supplies:</strong> ${ws.categories}</div>
          <div><strong>Min Order Value:</strong> ${formatINR(ws.minOrder)}</div>
          <div><strong>Turnaround:</strong> ${ws.deliveryHours}</div>
          <div><strong>Rating:</strong> <span style="color: #f59e0b; font-weight: 700;">${ws.rating}</span></div>
        </div>
        <div class="directory-btn-row">
          <button class="btn-dir-action" onclick="simulateWholesalerCall('${ws.name}', '${ws.phone}')">
            📞 Call Wholesaler
          </button>
          <button class="btn-dir-action" onclick="simulateWholesalerWhatsApp('${ws.name}')">
            💬 WhatsApp PO
          </button>
        </div>
      </div>
    `).join('');
  }
}

function joinWholesalePool(poolId) {
  const pool = WHOLESALER_POOLS.find(p => p.id === poolId);
  if (!pool) return;
  const increment = pool.unit === 'Tins' ? 2 : 50;
  pool.currentQty = Math.min(pool.targetQty, pool.currentQty + increment);
  pool.participatingStores += 1;
  showToast("Pool Order Updated", `Added store demand to ${pool.product}. Saved with wholesale rebate!`, "success");
  renderWholesalerNetwork();
}

function generateCombinedPurchaseOrder() {
  const lowStock = State.products.filter(p => p.stock <= p.reorderLevel);
  if (lowStock.length === 0) {
    showToast("No Shortages", "All product stock levels are currently healthy.", "info");
    return;
  }
  const totalPO = lowStock.reduce((acc, p) => acc + (p.reorderLevel * 2 * p.costPrice), 0);
  const poNumber = `PO-PUNE-${Math.floor(100 + Math.random() * 900)}`;
  showToast("Purchase Order Generated", `Created combined PO #${poNumber} for ${formatINR(totalPO)} to Pune Mandi Network!`, "success");
}

function simulateWholesalerCall(name, phone) {
  showToast("Dialing Wholesaler", `Connecting to ${name} (${phone})...`, "info");
}

function simulateWholesalerWhatsApp(name) {
  showToast("WhatsApp Order Inquiry", `Prepared product restocking memo for ${name}.`, "info");
}

// ==========================================================================
// 10. AI Assistant (Vision & Vernacular Voice Prototypes)
// ==========================================================================

function initAIAssistant() {
  // Preset demo trigger buttons
  const sampleScans = {
    'atta': {
      name: "Aashirvaad Shudh Chakki Atta 5kg",
      sku: "SKU-ATT-001",
      barcode: "8901030882104",
      confidence: "98.4%",
      estimatedPrice: 245.00,
      packagingStatus: "Intact Seal",
      suggestedAction: "In Stock (8 units) - Add 10 units"
    },
    'maggi': {
      name: "Maggi 2-Minute Masala Noodles 70g",
      sku: "SKU-MAG-004",
      barcode: "8901058843217",
      confidence: "96.8%",
      estimatedPrice: 14.00,
      packagingStatus: "Multipack 4x",
      suggestedAction: "In Stock (96 units) - Ready to Bill"
    },
    'dettol': {
      name: "Dettol Antiseptic Liquid 250ml",
      sku: "SKU-DET-008",
      barcode: "8901396112019",
      confidence: "94.2%",
      estimatedPrice: 156.00,
      packagingStatus: "Bottle Intact",
      suggestedAction: "Low Stock (5 units) - Restock Recommended"
    }
  };

  window.simulateVisionDetection = function(presetKey) {
    const item = sampleScans[presetKey];
    if (!item) return;

    const overlay = document.getElementById('visionBoundingBox');
    const label = document.getElementById('visionConfidenceLabel');
    const details = document.getElementById('visionDetectedDetails');

    if (overlay) overlay.style.display = 'flex';
    if (label) label.textContent = `${item.name.slice(0, 18)}... [${item.confidence}]`;

    if (details) {
      details.innerHTML = `
        <div>
          <div style="font-size: 0.72rem; color: #38bdf8; font-weight: 700; text-transform: uppercase;">Vision AI Identified Product</div>
          <div style="font-size: 1rem; font-weight: 800; color: #fff;">${item.name}</div>
          <div style="font-size: 0.75rem; color: #94a3b8; font-family: var(--font-mono);">Barcode: ${item.barcode} • Est. Rate: ${formatINRWithDecimals(item.estimatedPrice)}</div>
          <div style="font-size: 0.75rem; color: #4ade80; margin-top: 3px;">Status: ${item.packagingStatus}</div>
        </div>
        <div style="display: flex; gap: 0.5rem;">
          <button class="btn-white-solid" onclick="addDetectedItemToBill('${item.barcode}')">
            + Add to Bill
          </button>
        </div>
      `;
    }

    showToast("Product Detected", `Camera detected ${item.name} with ${item.confidence} confidence.`, "success");
  };

  window.addDetectedItemToBill = function(barcode) {
    const p = State.products.find(prod => prod.barcode === barcode);
    if (p) {
      addItemToPOSCart(p.id);
      navigateView('sales');
      showToast("Added to Bill", `Added 1x ${p.name} to active POS bill.`, "success");
    }
  };

  // Vernacular Voice Copilot Multi-Language Dataset
  const VOICE_SAMPLES_BY_LANG = {
    "Hindi": [
      {
        query: "दो पैकेट आशीर्वाद आटा और एक तेल बेचो",
        label: "Record Sale →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "2 पैकेट आशीर्वाद आटा और 1 पैकेट तेल बिल में जोड़ दिए गए हैं। कुल राशि: ₹638",
        actionText: "Load Items into POS Cart",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("Voice Action Executed", "Added 2x Atta and 1x Oil to Active Cart via Hindi voice command!", "success");
        }
      },
      {
        query: "टाटा नमक का स्टॉक कितना बचा है?",
        label: "Check Stock →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "टाटा नमक का वर्तमान स्टॉक 45 पैकेट उपलब्ध है। यह पर्याप्त मात्रा में है।",
        actionText: "Open Product in Table",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "आज का टोटल गल्ला कितना हुआ?",
        label: "Today's GMV →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "आज शाम तक 38 बिल बने हैं। कुल बिक्री ₹18,420 हुई है।",
        actionText: "View Overview Dashboard",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "MDH देगी मिर्च का नया भाव 85 रुपया करो",
        label: "Update Price →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH देगी मिर्च का विक्रय मूल्य ₹82 से बदलकर ₹85 कर दिया गया है।",
        actionText: "Update Rate Now",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("Rate Updated", "MDH Deggi Mirch price updated to ₹85.00", "success");
          }
        }
      }
    ],
    "English": [
      {
        query: "Sell 2 packets of Aashirvaad Atta and 1 Sunflower Oil",
        label: "Record Sale →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "Added 2 packs of Aashirvaad Atta and 1 Sunflower Oil to the active bill. Total: ₹638.00",
        actionText: "Load Items into POS Cart",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("Voice Action Executed", "Added 2x Atta and 1x Oil to Active Cart via English voice command!", "success");
        }
      },
      {
        query: "What is the current stock of Tata Salt?",
        label: "Check Stock →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "Tata Salt inventory is at 45 packets. Stock level is healthy.",
        actionText: "Open Product in Table",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "What are today's total store sales?",
        label: "Today's GMV →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "Today's total sales stand at ₹18,420 across 38 customer bills.",
        actionText: "View Overview Dashboard",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "Update MDH Deggi Mirch selling price to 85 rupees",
        label: "Update Price →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH Deggi Mirch selling rate has been updated from ₹82 to ₹85.",
        actionText: "Update Rate Now",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("Rate Updated", "MDH Deggi Mirch price updated to ₹85.00", "success");
          }
        }
      }
    ],
    "Marathi": [
      {
        query: "दोन पाकिटं आशीर्वाद पीठ आणि एक तेल विका",
        label: "विक्री नोंदवा →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "2 पाकिटं आशीर्वाद पीठ आणि 1 पाकीट तेल बिलामध्ये जोडले गेले आहेत. एकूण रक्कम: ₹638",
        actionText: "बिलामध्ये जोडा (Load into POS)",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("व्हॉइस कृती पूर्ण", "आशीर्वाद पीठ व तेल बिलात जोडले!", "success");
        }
      },
      {
        query: "टाटा मिठाचा साठा किती शिल्लक आहे?",
        label: "साठा तपासा →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "टाटा मिठाचा साठा 45 पाकिटं उपलब्ध आहे. साठा पुरेसा आहे.",
        actionText: "उत्पादन तक्त्यात पहा",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "आजचा एकूण गल्ला किती झाला?",
        label: "एकूण गल्ला →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "आज एकूण 38 बिले तयार झाली आहेत. एकूण गल्ला ₹18,420 झाला आहे.",
        actionText: "डॅशबोर्ड पहा",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "MDH मिरचीचा नवीन भाव 85 रुपये करा",
        label: "दर बदला →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH मिरचीचा विक्री दर ₹82 वरून ₹85 करण्यात आला आहे.",
        actionText: "दर अद्यतनित करा",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("दर बदलला", "MDH मिरचीचा दर ₹85 करण्यात आला.", "success");
          }
        }
      }
    ],
    "Hinglish": [
      {
        query: "2 packet Aashirvaad Atta aur 1 oil add karo bill mein",
        label: "Record Sale →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "2 packets Aashirvaad Atta aur 1 Oil bill mein add kar diya hai. Total amount: ₹638",
        actionText: "Load Items into POS Cart",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("Voice Action Executed", "Added 2x Atta and 1x Oil to Active Cart!", "success");
        }
      },
      {
        query: "Tata Salt ka stock kitna bacha hai?",
        label: "Check Stock →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "Tata Salt ka current stock 45 packets available hai. Healthy inventory level.",
        actionText: "Open Product in Table",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "Aaj ka total galla kitna hua?",
        label: "Today's GMV →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "Aaj abhi tak 38 bills bane hain. Total sale ₹18,420 hui hai.",
        actionText: "View Overview Dashboard",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "MDH mirch ka new rate 85 rupees update karo",
        label: "Update Price →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH mirch ka rate ₹82 se update karke ₹85 kar diya gaya hai.",
        actionText: "Update Rate Now",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("Rate Updated", "MDH Deggi Mirch price updated to ₹85.00", "success");
          }
        }
      }
    ],
    "Tamil": [
      {
        query: "2 ஆசீர்வாத் மாவு மற்றும் 1 எண்ணெய் பில் போடுங்க",
        label: "விற்பனை பதிவு →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "2 ஆசீர்வாத் மாவு மற்றும் 1 எண்ணெய் பில்லில் சேர்க்கப்பட்டது. மொத்தம்: ₹638",
        actionText: "பில்லில் சேர்க்கவும் (Add to POS)",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("குரல் கட்டளை", "பொருட்கள் பில்லில் சேர்க்கப்பட்டன!", "success");
        }
      },
      {
        query: "டாடா உப்பு இருப்பு எவ்வளவு உள்ளது?",
        label: "இருப்பு சரிபார் →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "டாடா உப்பு தற்போது 45 பாக்கெட்டுகள் இருப்பில் உள்ளன.",
        actionText: "அட்டவணையில் பார்க்க",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "இன்றைய மொத்த விற்பனை எவ்வளவு?",
        label: "மொத்த வருமானம் →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "இன்று மொத்தம் 38 பில்கள். மொத்த விற்பனை ₹18,420.",
        actionText: "முகப்பு பார்க்க",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "MDH மிளகாய் தூள் விலை ₹85 ஆக மாற்றுங்கள்",
        label: "விலை மாற்று →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH மிளகாய் தூள் விலை ₹85 ஆக மாற்றப்பட்டது.",
        actionText: "விலை புதுப்பி",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("விலை புதுப்பிக்கப்பட்டது", "MDH மிளகாய் விலை ₹85", "success");
          }
        }
      }
    ],
    "Gujarati": [
      {
        query: "બે પેકેટ આશીર્વાદ લોટ અને એક તેલનું બિલ બનાવો",
        label: "વેચાણ નોંધો →",
        intent: "POS_ADD_ITEMS",
        entities: "Aashirvaad Atta (qty: 2), Sunflower Oil (qty: 1)",
        response: "2 પેકેટ આશીર્વાદ લોટ અને 1 તેલ બિલમાં ઉમેરવામાં આવ્યા છે. કુલ રકમ: ₹638",
        actionText: "બિલમાં ઉમેરો (Add to POS)",
        execute: () => {
          const atta = State.products.find(p => p.sku === 'SKU-ATT-001');
          const oil = State.products.find(p => p.sku === 'SKU-OIL-002');
          if (atta) State.cart.push({ productId: atta.id, name: atta.name, price: atta.sellingPrice, unit: atta.unit, qty: 2 });
          if (oil) State.cart.push({ productId: oil.id, name: oil.name, price: oil.sellingPrice, unit: oil.unit, qty: 1 });
          navigateView('sales');
          showToast("વૉઇસ આદેશ", "આશીર્વાદ લોટ અને તેલ બિલમાં ઉમેરાયું!", "success");
        }
      },
      {
        query: "ટાટા મીઠાનો સ્ટોક કેટલો બાકી છે?",
        label: "સ્ટોક તપાસો →",
        intent: "CHECK_STOCK",
        entities: "Item: Tata Salt",
        response: "ટાટા મીઠાનો 45 પેકેટ સ્ટોક ઉપલબ્ધ છે. પૂરતો જથ્થો છે.",
        actionText: "કોષ્ટકમાં જુઓ",
        execute: () => {
          State.productSearchTerm = "Tata Salt";
          navigateView('products');
          const input = document.getElementById('productSearchInput');
          if (input) input.value = "Tata Salt";
          renderProductsTable();
        }
      },
      {
        query: "આજનો કુલ ગલ્લો કેટલો થયો?",
        label: "કુલ આવક →",
        intent: "QUERY_TODAY_SALES",
        entities: "Period: Today",
        response: "આજે અત્યાર સુધી 38 બિલ બન્યા છે. કુલ વેચાણ ₹18,420 થયું છે.",
        actionText: "ડેશબોર્ડ જુઓ",
        execute: () => {
          navigateView('overview');
        }
      },
      {
        query: "MDH મરચાનો નવો ભાવ 85 રૂપિયા કરો",
        label: "ભાવ અપડેટ →",
        intent: "UPDATE_PRICE",
        entities: "Item: MDH Deggi Mirch, New Price: 85",
        response: "MDH મરચાનો ભાવ ₹82 થી બદલીને ₹85 કરવામાં આવ્યો છે.",
        actionText: "ભાવ અપડેટ કરો",
        execute: () => {
          const item = State.products.find(p => p.sku === 'SKU-MDH-009');
          if (item) {
            item.sellingPrice = 85.00;
            saveProducts();
            showToast("ભાવ બદલાયો", "MDH મરચાનો ભાવ ₹85 કરવામાં આવ્યો.", "success");
          }
        }
      }
    ]
  };

  window.selectVoiceLanguage = function(lang) {
    State.aiPrototype.selectedLanguage = lang;
    
    // Update active class on buttons
    document.querySelectorAll('#voiceLanguagePills .lang-pill').forEach(btn => {
      if (btn.dataset.lang === lang) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    });

    renderVoiceSampleChips(lang);
    showToast("Language Selected", `Vernacular Voice Copilot switched to ${lang}.`, "info");
  };

  window.renderVoiceSampleChips = function(lang) {
    const container = document.getElementById('voiceSamplesContainer');
    if (!container) return;

    const samples = VOICE_SAMPLES_BY_LANG[lang] || VOICE_SAMPLES_BY_LANG["Hindi"];
    container.innerHTML = samples.map((sample, idx) => `
      <div class="voice-sample-chip" onclick="simulateVoiceQuery(${idx})">
        <span>🗣️ "${sample.query}"</span>
        <span style="font-size: 0.7rem; color: var(--primary-600); font-weight: 700;">${sample.label || 'Execute →'}</span>
      </div>
    `).join('');
  };

  window.simulateVoiceQuery = function(index) {
    const lang = State.aiPrototype.selectedLanguage || 'Hindi';
    const samples = VOICE_SAMPLES_BY_LANG[lang] || VOICE_SAMPLES_BY_LANG['Hindi'];
    const sample = samples[index];
    if (!sample) return;

    const micBtn = document.getElementById('aiMicButton');
    if (micBtn) {
      micBtn.classList.add('recording');
      setTimeout(() => micBtn.classList.remove('recording'), 1000);
    }

    const transcriptCard = document.getElementById('voiceTranscriptCard');
    if (transcriptCard) {
      transcriptCard.innerHTML = `
        <div class="transcript-header">Processed Vernacular Voice Input (${lang})</div>
        <div style="font-size: 1rem; font-weight: 700; color: var(--slate-900); margin-bottom: 0.5rem;">
          "${sample.query}"
        </div>
        <div style="display: flex; gap: 0.75rem; font-size: 0.75rem; margin-bottom: 0.65rem;">
          <span class="transcript-intent">Intent: ${sample.intent}</span>
          <span style="color: var(--slate-500);">Confidence: 98.2%</span>
        </div>
        <div style="background: #ffffff; border-radius: var(--radius-sm); padding: 0.75rem; border: 1px solid var(--slate-200); margin-bottom: 0.75rem;">
          <div style="font-size: 0.72rem; color: var(--slate-500); font-weight: 700;">VyaparAI Voice Response:</div>
          <div style="font-size: 0.88rem; font-weight: 600; color: var(--slate-800); margin-top: 2px;">
            🗣️ "${sample.response}"
          </div>
        </div>
        <button class="btn-primary-action" style="width: 100%; justify-content: center;" id="btnExecuteVoiceAction">
          ⚡ Execute: ${sample.actionText}
        </button>
      `;

      document.getElementById('btnExecuteVoiceAction').onclick = sample.execute;
    }
  };

  // Initialize voice chips for active language
  renderVoiceSampleChips(State.aiPrototype.selectedLanguage || 'Hindi');
}

// ==========================================================================
// 11. Global Omnibar Search (Ctrl + K) & Notifications
// ==========================================================================

function openOmnibar() {
  const modal = document.getElementById('omnibarModalBackdrop');
  const input = document.getElementById('omnibarInput');
  if (modal) {
    modal.classList.add('active');
    if (input) {
      input.value = '';
      input.focus();
      renderOmnibarResults('');
    }
  }
}

function closeOmnibar() {
  const modal = document.getElementById('omnibarModalBackdrop');
  if (modal) modal.classList.remove('active');
}

function renderOmnibarResults(query) {
  const container = document.getElementById('omnibarResultsContainer');
  if (!container) return;

  const q = query.toLowerCase().trim();

  // Search matching products
  const matchingProducts = State.products.filter(p =>
    p.name.toLowerCase().includes(q) ||
    p.category.toLowerCase().includes(q) ||
    p.sku.toLowerCase().includes(q)
  ).slice(0, 4);

  // Search matching quick actions
  const quickActions = [
    { title: "Record New Sale (POS)", view: "sales", icon: "🛒" },
    { title: "Add New Product SKU", action: () => { closeOmnibar(); openAddProductModal(); }, icon: "➕" },
    { title: "View Wholesaler B2B Pool", view: "wholesaler", icon: "🤝" },
    { title: "Open AI Assistant Copilot", view: "ai-assistant", icon: "✨" },
    { title: "Export Inventory CSV", action: () => { closeOmnibar(); exportProductsToCSV(); }, icon: "📥" }
  ].filter(a => a.title.toLowerCase().includes(q));

  container.innerHTML = `
    <div class="omnibar-result-group-title">Matching Products</div>
    ${matchingProducts.length === 0 ? '<div style="padding: 0.5rem; font-size: 0.8rem; color: var(--slate-400);">No products match</div>' : ''}
    ${matchingProducts.map(p => `
      <div class="omnibar-result-item" onclick="onOmnibarSelectProduct('${p.id}')">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <span>${p.emoji || '📦'}</span>
          <div>
            <div style="font-size: 0.85rem; font-weight: 700;">${p.name}</div>
            <div style="font-size: 0.72rem; color: var(--slate-500);">${p.category} • ${p.stock} in stock</div>
          </div>
        </div>
        <div style="font-weight: 800; color: var(--primary-700);">${formatINRWithDecimals(p.sellingPrice)}</div>
      </div>
    `).join('')}

    <div class="omnibar-result-group-title" style="margin-top: 0.5rem;">Quick Navigation & Actions</div>
    ${quickActions.map((act, i) => `
      <div class="omnibar-result-item" id="omnibarAction_${i}">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <span>${act.icon}</span>
          <span style="font-size: 0.85rem; font-weight: 600;">${act.title}</span>
        </div>
        <span style="font-size: 0.72rem; color: var(--slate-400);">Jump ↵</span>
      </div>
    `).join('')}
  `;

  // Attach click listeners to actions
  quickActions.forEach((act, i) => {
    const el = document.getElementById(`omnibarAction_${i}`);
    if (el) {
      el.onclick = () => {
        closeOmnibar();
        if (act.view) navigateView(act.view);
        if (act.action) act.action();
      };
    }
  });
}

function onOmnibarSelectProduct(productId) {
  closeOmnibar();
  addItemToPOSCart(productId);
  navigateView('sales');
}

// Notifications Dropdown Toggle
function toggleNotificationDropdown() {
  const dropdown = document.getElementById('notificationDropdown');
  if (dropdown) {
    dropdown.classList.toggle('active');
  }
}

function markAllNotificationsRead() {
  State.notifications.forEach(n => n.unread = false);
  const badge = document.getElementById('notifBadgeCount');
  if (badge) badge.style.display = 'none';
  renderNotifications();
}

function renderNotifications() {
  const list = document.getElementById('notificationList');
  if (!list) return;

  list.innerHTML = State.notifications.map(n => `
    <div class="notif-item ${n.unread ? 'unread' : ''}">
      <div class="notif-icon-col">
        ${n.type === 'warning' ? '⚠️' : n.type === 'ai' ? '💡' : '🚚'}
      </div>
      <div class="notif-content-col">
        <h5>${n.title}</h5>
        <p>${n.message}</p>
      </div>
    </div>
  `).join('');
}

// ==========================================================================
// 12. Application Initialization & Keyboard Shortcuts
// ==========================================================================

document.addEventListener('DOMContentLoaded', () => {
  initDataStore();
  applyStoreLocationToUI();
  detectUserLocation(true);
  renderNotifications();
  navigateView('overview');

  // Sidebar navigation click delegation
  document.querySelectorAll('.nav-item').forEach(button => {
    button.addEventListener('click', () => {
      const view = button.dataset.view;
      if (view) navigateView(view);
    });
  });

  // Topbar quick sale button
  const topbarSaleBtn = document.getElementById('btnTopbarQuickSale');
  if (topbarSaleBtn) {
    topbarSaleBtn.addEventListener('click', () => navigateView('sales'));
  }

  // Topbar search input click opens Omnibar
  const topbarSearchInput = document.getElementById('topbarSearchInput');
  if (topbarSearchInput) {
    topbarSearchInput.addEventListener('focus', openOmnibar);
  }

  // Omnibar input typing
  const omnibarInput = document.getElementById('omnibarInput');
  if (omnibarInput) {
    omnibarInput.addEventListener('input', (e) => {
      renderOmnibarResults(e.target.value);
    });
  }

  // Products Search input
  const prodSearchInput = document.getElementById('productSearchInput');
  if (prodSearchInput) {
    prodSearchInput.addEventListener('input', (e) => {
      State.productSearchTerm = e.target.value;
      renderProductsTable();
    });
  }

  // Category filter pills on Products page
  document.querySelectorAll('.filter-pill[data-category]').forEach(pill => {
    pill.addEventListener('click', () => {
      document.querySelectorAll('.filter-pill[data-category]').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      State.categoryFilter = pill.dataset.category;
      renderProductsTable();
    });
  });

  // Stock status select filter
  const stockSelect = document.getElementById('productStockFilterSelect');
  if (stockSelect) {
    stockSelect.addEventListener('change', (e) => {
      State.stockStatusFilter = e.target.value;
      renderProductsTable();
    });
  }

  // Sorting select filter
  const sortSelect = document.getElementById('productSortSelect');
  if (sortSelect) {
    sortSelect.addEventListener('change', (e) => {
      State.productSortBy = e.target.value;
      renderProductsTable();
    });
  }

  // Product Form submit
  const prodForm = document.getElementById('productForm');
  if (prodForm) {
    prodForm.addEventListener('submit', saveProductForm);
  }

  // POS Search input
  const posSearchEl = document.getElementById('posCatalogSearchInput');
  if (posSearchEl) {
    posSearchEl.addEventListener('input', (e) => {
      posSearchQuery = e.target.value;
      renderPOSCatalog();
    });
  }

  // POS Category filter pills
  document.querySelectorAll('.filter-pill[data-pos-cat]').forEach(pill => {
    pill.addEventListener('click', () => {
      document.querySelectorAll('.filter-pill[data-pos-cat]').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      posCategoryFilter = pill.dataset.posCat;
      renderPOSCatalog();
    });
  });

  // Mobile nav toggle
  const mobileToggle = document.getElementById('mobileNavToggle');
  const sidebar = document.getElementById('appSidebar');
  if (mobileToggle && sidebar) {
    mobileToggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }

  // Global Keyboard Shortcuts
  document.addEventListener('keydown', (e) => {
    // Ctrl + K or Cmd + K opens Omnibar
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openOmnibar();
    }
    // F2 opens Quick POS Billing
    if (e.key === 'F2') {
      e.preventDefault();
      navigateView('sales');
    }
    // Escape closes modals
    if (e.key === 'Escape') {
      closeProductModal();
      closeReceiptModal();
      closeOmnibar();
      closeLocationModal();
      const notif = document.getElementById('notificationDropdown');
      if (notif) notif.classList.remove('active');
    }
  });

  console.log("VyaparAI Kirana Inventory & POS System initialized successfully.");
});
