interface ProductImageInfo {
    src: string;
    alt: string;
    style: string;
}

interface RatingInfo {
    rating: string;
    count: number;
    isNew?: boolean;
}

interface ProductVariant {
    variant_id: string;
    product_id: string;
    sku: string;
    size_label: string;
    quantity_ml: number;
    price_inr: number;
    stock_qty: number;
}

interface Product {
    product_id: string;
    name: string;
    category_id: string;
    price_inr: number;
    description: string;
    flavor_profile?: string;
    ingredients?: string[];
    allergens?: string[];
    dietary_tags?: string[];
    synonyms?: string[];
    seasonal?: boolean;
    variants: ProductVariant[];
}

interface CartItem {
    variantId: string;
    productId: string;
    name: string;
    sizeLabel: string;
    quantityMl: number;
    unitPriceInr: number;
    quantity: number;
    stockQty: number;
}

interface StoreUser {
    id: string;
    email: string;
    username?: string;
    name: string;
    avatarId?: string;
    phone?: string;
    addressLine?: string;
    area?: string;
    pincode?: string;
    eta?: { minMinutes: number; maxMinutes: number; zone: string };
    createdAt?: string;
}

interface SmsDispatchInfo {
    message?: string;
    phone?: string;
    to?: string;
    otp?: string;
}

interface OrderTrackingMilestone {
    status: string;
    label: string;
    detail: string;
    scheduledAt: string;
    completed: boolean;
}

interface OrderTracking {
    mode: string;
    status: string;
    estimatedDeliveryStart: string;
    estimatedDeliveryEnd: string;
    estimateLabel: string;
    timeline: OrderTrackingMilestone[];
}

interface Order {
    orderId: string;
    orderNumber: string;
    status: string;
    paymentMethod?: string;
    customerPhone?: string;
    deliveryAddress?: string;
    deliveryPincode?: string;
    etaMinMinutes?: number;
    etaMaxMinutes?: number;
    deliveryOtp?: string;
    otpVerified?: boolean;
    totalInr: number;
    createdAt: string;
    canCancel?: boolean;
    cancelledAt?: string | null;
    items: Array<{
        name: string;
        sizeLabel: string;
        quantity: number;
        unitPriceInr: number;
        lineTotalInr?: number;
    }>;
    tracking: OrderTracking;
}

const PAGE_SIZE = 12;
const FEATURED_IDS = new Set(["prod-vanilla-bean", "prod-salted-caramel", "prod-berry-swirl"]);
const PRODUCT_IMAGES = {
    "prod-vanilla-bean": {
        src: "assets/vanilla-bean.png",
        alt: "Vanilla bean ice cream tub",
        style: "vanilla"
    },
    "prod-salted-caramel": {
        src: "assets/gemini-catalog/salted-caramel-swirl.webp",
        alt: "Salted caramel ice cream with caramel ribbons and flaky sea salt",
        style: "studio"
    },
    "prod-berry-swirl": {
        src: "assets/berry-swirl.png",
        alt: "Berry swirl ice cream with fruit pieces",
        style: "berry"
    },
    "prod-belgian-chocolate": {
        src: "assets/gemini-catalog/belgian-dark-chocolate.webp",
        alt: "Belgian dark chocolate ice cream with chocolate curls and cocoa",
        style: "studio"
    },
    "prod-alphonso-mango": {
        src: "assets/artisan-catalog/saffron-cream-alphonso-mango.webp",
        alt: "Saffron and Cream Alphonso Mango ice cream pint",
        style: "catalog"
    },
    "prod-pistachio-kulfi": {
        src: "assets/artisan-catalog/royal-kulfi-kesar-pista.webp",
        alt: "Royal Kulfi Co. Kesar Pista kulfi pint",
        style: "catalog"
    },
    "prod-cookies-and-cream": {
        src: "assets/artisan-catalog/crumb-cold-cookies-and-cream.webp",
        alt: "Crumb and Cold Cookies and Cream ice cream pint",
        style: "catalog"
    },
    "prod-mint-chocolate-chip": {
        src: "assets/artisan-catalog/frostleaf-mint-chocolate-chip.webp",
        alt: "FrostLeaf Mint Chocolate Chip ice cream pint",
        style: "catalog"
    },
    "prod-tender-coconut": {
        src: "assets/artisan-catalog/tropichill-tender-coconut.webp",
        alt: "TropiChill Tender Coconut ice cream pint",
        style: "catalog"
    },
    "prod-belgian-waffle": {
        src: "assets/gemini-catalog/belgian-waffle.webp",
        alt: "Belgian waffle ice cream scoops with maple drizzle and waffle garnish",
        style: "studio"
    },
    "prod-coffee-cream": {
        src: "assets/gemini-catalog/coffee-cream.webp",
        alt: "Coffee ice cream scoops dusted with cocoa and roasted coffee beans",
        style: "studio"
    },
    "prod-honeycomb-crunch": {
        src: "assets/gemini-catalog/honeycomb-crunch.webp",
        alt: "Honeycomb crunch ice cream with honey drizzle and toffee pieces",
        style: "studio"
    },
    "prod-malted-milk": {
        src: "assets/gemini-catalog/malted-milk.webp",
        alt: "Malted milk ice cream topped with malt powder and chocolate malt balls",
        style: "studio"
    },
    "prod-strawberry-cheesecake": {
        src: "assets/gemini-catalog/strawberry-cheesecake.webp",
        alt: "Strawberry cheesecake ice cream with berry swirl and biscuit crumble",
        style: "studio"
    },
    "prod-butterscotch-crunch": {
        src: "assets/gemini-catalog/butterscotch-crunch.webp",
        alt: "Butterscotch ice cream with caramel sauce and crunchy praline",
        style: "studio"
    },
    "prod-brown-bread": {
        src: "assets/gemini-catalog/brown-bread.webp",
        alt: "Brown bread ice cream with toasted bread crumbs",
        style: "studio"
    },
    "prod-malai-kulfi": {
        src: "assets/gemini-catalog/malai-kulfi.webp",
        alt: "Malai kulfi with saffron, pistachios, and sliced almonds",
        style: "studio"
    },
    "prod-mango-sorbet": {
        src: "assets/gemini-catalog/mango-sorbet.webp",
        alt: "Mango sorbet with fresh mint and ripe mango pieces",
        style: "studio"
    },
    "prod-lemon-zest": {
        src: "assets/gemini-catalog/lemon-zest.webp",
        alt: "Lemon zest sorbet with lemon curls and mint",
        style: "studio"
    },
    "prod-jamun-sorbet": {
        src: "assets/gemini-catalog/jamun-sorbet.webp",
        alt: "Jamun sorbet with mint and fresh jamun berries",
        style: "studio"
    },
    "prod-dark-chocolate": {
        src: "assets/gemini-catalog/belgian-dark-chocolate.webp",
        alt: "Dark chocolate ice cream with chocolate curls and cocoa",
        style: "studio"
    },
    "prod-vegan-pistachio": {
        src: "assets/gemini-catalog/roasted-pistachio.webp",
        alt: "Roasted pistachio ice cream topped with crushed pistachios",
        style: "studio"
    },
    "prod-drumstick-crushed-it": {
        src: "assets/featured-catalog/drumstick-crushed-it.webp",
        alt: "Drumstick Crushed It! Sundae Cones box",
        style: "catalog"
    },
    "prod-drumstick-fudgy-brownie": {
        src: "assets/featured-catalog/drumstick-fudgy-brownie-batter.webp",
        alt: "Drumstick Fudgy Brownie Batter Sundae Cones box",
        style: "catalog"
    },
    "prod-skinny-cow-vanilla-caramel": {
        src: "assets/featured-catalog/skinny-cow-vanilla-caramel.webp",
        alt: "Skinny Cow I Fell for Vanilla Caramel Light Ice Cream Cones box",
        style: "catalog"
    },
    "prod-haagen-dazs-peanut-butter-brittle": {
        src: "assets/featured-catalog/haagen-dazs-peanut-butter-brittle.webp",
        alt: "Häagen-Dazs Peanut Butter Brittle Ice Cream pint",
        style: "catalog"
    },
    "prod-haagen-dazs-salted-brown-butter": {
        src: "assets/featured-catalog/haagen-dazs-salted-brown-butter-cookie.webp",
        alt: "Häagen-Dazs Salted Brown Butter Cookie Ice Cream pint",
        style: "catalog"
    },
    "prod-haagen-dazs-summer-berry-cones": {
        src: "assets/featured-catalog/haagen-dazs-summer-berry-cones.webp",
        alt: "Häagen-Dazs Summer Berry Belgian Waffle Cones box",
        style: "catalog"
    },
    "prod-haagen-dazs-mini-dulce-de-leche": {
        src: "assets/featured-catalog/haagen-dazs-mini-dulce-de-leche.webp",
        alt: "Häagen-Dazs Mini Dulce De Leche Ice Cream Bars box",
        style: "catalog"
    },
    "prod-haagen-dazs-mini-vanilla-milk-choc": {
        src: "assets/featured-catalog/haagen-dazs-mini-vanilla-milk-chocolate.webp",
        alt: "Häagen-Dazs Mini Vanilla Milk Chocolate Ice Cream Bars box",
        style: "catalog"
    },
    "prod-haagen-dazs-passion-fruit-pear": {
        src: "assets/featured-catalog/haagen-dazs-passion-fruit-pear-sorbet.webp",
        alt: "Häagen-Dazs Passion Fruit and Sweet Pear Sorbet pint",
        style: "catalog"
    }
};
const PRODUCT_RATINGS = {
    "prod-drumstick-crushed-it": { rating: "4.2", count: 78 },
    "prod-drumstick-fudgy-brownie": { rating: "4.8", count: 137 },
    "prod-skinny-cow-vanilla-caramel": { rating: "4.1", count: 117 },
    "prod-haagen-dazs-peanut-butter-brittle": { rating: "4.7", count: 138, isNew: true },
    "prod-haagen-dazs-salted-brown-butter": { rating: "4.7", count: 138 },
    "prod-haagen-dazs-summer-berry-cones": { rating: "4.7", count: 138 },
    "prod-haagen-dazs-mini-dulce-de-leche": { rating: "4.8", count: 35, isNew: true },
    "prod-haagen-dazs-mini-vanilla-milk-choc": { rating: "4.9", count: 404 },
    "prod-haagen-dazs-passion-fruit-pear": { rating: "4.6", count: 260 }
};
const REPRESENTATIVE_IMAGES = [
    { src: "assets/gemini-catalog/belgian-waffle.webp" },
    { src: "assets/gemini-catalog/coffee-cream.webp" },
    { src: "assets/gemini-catalog/honeycomb-crunch.webp" },
    { src: "assets/gemini-catalog/malted-milk.webp" },
    { src: "assets/gemini-catalog/strawberry-cheesecake.webp" },
    { src: "assets/gemini-catalog/butterscotch-crunch.webp" },
    { src: "assets/gemini-catalog/brown-bread.webp" },
    { src: "assets/gemini-catalog/malai-kulfi.webp" },
    { src: "assets/gemini-catalog/mango-sorbet.webp" },
    { src: "assets/gemini-catalog/lemon-zest.webp" },
    { src: "assets/gemini-catalog/jamun-sorbet.webp" },
    { src: "assets/gemini-catalog/belgian-dark-chocolate.webp" },
    { src: "assets/gemini-catalog/roasted-pistachio.webp" },
    { src: "assets/gemini-catalog/salted-caramel-swirl.webp" }
];
const ARTISAN_VISUAL_FILES = new Set([
    "velvet-scoop-belgian-dark-chocolate.webp",
    "saffron-cream-alphonso-mango.webp",
    "meadow-churn-madagascar-vanilla-bean.webp",
    "nutty-bliss-roasted-pistachio.webp",
    "berrycraft-fresh-strawberry-swirl.webp",
    "royal-kulfi-kesar-pista.webp",
    "crumb-cold-cookies-and-cream.webp",
    "golden-melt-salted-caramel-crunch.webp",
    "frostleaf-mint-chocolate-chip.webp",
    "tropichill-tender-coconut.webp"
]);
const CATEGORY_LABELS = {
    classic: "Classic",
    fruit: "Fruit",
    chocolate: "Chocolate",
    nut: "Nut",
    seasonal: "Seasonal",
    vegan: "Vegan"
};
const GUEST_CART_STORAGE_KEY = "frostbite-guest-cart-v1";
const FROSTY_AVATARS = [
    { id: "wave", label: "Wave" },
    { id: "peek", label: "Peek-a-boo" },
    { id: "celebrate", label: "Celebrate" },
    { id: "oops", label: "Oops!" },
    { id: "thinking", label: "Thinking" },
    { id: "sleepy", label: "Sleepy" }
];
const VALID_AVATAR_IDS = new Set(FROSTY_AVATARS.map((avatar) => avatar.id));
const LOGIN_MOOD_COPY: Record<string, string> = {
    wave: "Frosty says hi! Ready for scoops?",
    peek: "No peeking at your password!",
    oops: "Oops! Double-check those details.",
    celebrate: "Yay! Welcome back to FrostBite!",
    thinking: "Hmm, picking your favourite Frosty...",
    sleepy: "Cozy mode! Pick your Frosty alias."
};

const cart: CartItem[] = [];
let products: Product[] = [];
let cartCatalog: Product[] = [];
let cartVariantsById = new Map();
let totalProducts = 0;
let catalogRequest: AbortController | null = null;
let catalogRequestVersion = 0;
let currentUser: StoreUser | null = null;
let authMode = "login";
let cartBusy = false;
let authProvider = "local";
let avatarBusy = false;
let aiRecommendRequest: AbortController | null = null;
let aiRecommendRequestVersion = 0;

interface AiRecommendationItem {
    product: Product;
    variant: ProductVariant;
    reason?: string;
}

let aiRecommendedItems: AiRecommendationItem[] = [];

const cartOverlay = document.querySelector(".cart-overlay");
const cartItems = document.querySelector(".cart-items");
const cartCount = document.querySelector("#cart-count");
const cartTotal = document.querySelector("#cart-total");
const cartStatus = document.querySelector("#cart-status");
const clearCartButton = document.querySelector<HTMLButtonElement>("#clear-cart-button");
const orderReceipt = document.querySelector<HTMLElement>("#order-receipt");
const checkoutButton = document.querySelector<HTMLButtonElement>("#checkout-button");
const heroVideo = document.querySelector<HTMLVideoElement>(".hero-video");
const productGrid = document.querySelector("#product-grid");
const artisanPhotoStrip = document.querySelector(".artisan-photo-strip");
const catalogStatus = document.querySelector("#catalog-status");
const loadMoreButton = document.querySelector<HTMLButtonElement>("#load-more");
const aiConciergeCard = document.querySelector<HTMLElement>(".ai-concierge-card");
const aiConciergeAvatar = document.querySelector<HTMLImageElement>("#ai-concierge-avatar");
const aiChatLog = document.querySelector<HTMLElement>("#ai-chat-log");
const aiFollowupPills = document.querySelector<HTMLElement>("#ai-followup-pills");
const aiConciergeForm = document.querySelector<HTMLFormElement>("#ai-concierge-form");
const aiQueryInput = document.querySelector<HTMLInputElement>("#ai-query-input");
const aiConciergeSubmit = document.querySelector<HTMLButtonElement>("#ai-concierge-submit");
const aiConciergeResults = document.querySelector<HTMLElement>("#ai-concierge-results");
const aiConciergeReply = document.querySelector<HTMLElement>("#ai-concierge-reply");
const aiConciergeGrid = document.querySelector<HTMLElement>("#ai-concierge-grid");
const aiPromptButtons = document.querySelectorAll<HTMLButtonElement>("[data-ai-prompt]");
const productDetailPage = document.querySelector<HTMLElement>("#product-detail-page");
const productDetailLoading = document.querySelector<HTMLElement>("#product-detail-loading");
const productDetailError = document.querySelector<HTMLElement>("#product-detail-error");
const productDetailErrorTitle = document.querySelector<HTMLElement>("#product-detail-error-title");
const productDetailErrorMessage = document.querySelector<HTMLElement>("#product-detail-error-message");
const searchInput = document.querySelector<HTMLInputElement>("#product-search");
const categorySelect = document.querySelector<HTMLSelectElement>("#search-category");
const searchForm = document.querySelector("#search-form");
const navigationOverlay = document.querySelector("#navigation-overlay");
const openMenuButton = document.querySelector<HTMLButtonElement>("#open-menu");
const closeMenuButton = document.querySelector<HTMLButtonElement>("#close-menu");
const deliveryLocationCopy = document.querySelector<HTMLElement>(".delivery-location-copy");
const cartEtaBanner = document.querySelector<HTMLElement>("#cart-eta-banner");
const addressDialog = document.querySelector<HTMLDialogElement>("#address-dialog");
const addressForm = document.querySelector<HTMLFormElement>("#address-form");
const addressNameInput = document.querySelector<HTMLInputElement>("#address-name");
const addressLineInput = document.querySelector<HTMLInputElement>("#address-line");
const addressAreaInput = document.querySelector<HTMLInputElement>("#address-area");
const addressPincodeInput = document.querySelector<HTMLInputElement>("#address-pincode");
const addressPhoneInput = document.querySelector<HTMLInputElement>("#address-phone");
const addressEtaPreview = document.querySelector<HTMLElement>("#address-eta-preview");
const addressSaveStatus = document.querySelector<HTMLElement>("#address-save-status");
const addressSaveButton = document.querySelector<HTMLButtonElement>("#address-save-button");
const loginOverlay = document.querySelector("#login-overlay");
const loginEmail = document.querySelector<HTMLInputElement>("#login-email");
const loginEmailLabel = document.querySelector<HTMLLabelElement>("#login-email-label");
const loginPassword = document.querySelector<HTMLInputElement>("#login-password");
const loginName = document.querySelector<HTMLInputElement>("#login-name");
const loginNameField = document.querySelector<HTMLElement>("#login-name-field");
const loginUsername = document.querySelector<HTMLInputElement>("#login-username");
const loginUsernameField = document.querySelector<HTMLElement>("#login-username-field");
const loginMessage = document.querySelector("#login-message");
const loginSubtitle = document.querySelector("#login-subtitle");
const loginSubmit = document.querySelector<HTMLButtonElement>("#login-submit");
const passwordHint = document.querySelector("#password-hint");
const accountPanel = document.querySelector<HTMLElement>("#account-panel");
const accountEmail = document.querySelector("#account-email");
const accountUsername = document.querySelector<HTMLElement>("#account-username");
const accountGreeting = document.querySelector("#account-greeting");
const accountNameForm = document.querySelector<HTMLFormElement>("#account-name-form");
const accountNameInput = document.querySelector<HTMLInputElement>("#account-name-input");
const accountNameMessage = document.querySelector("#account-name-message");
const accountOrders = document.querySelector("#account-orders");
const accountMessage = document.querySelector("#account-message");
const avatarPicker = document.querySelector<HTMLElement>("#avatar-picker");
const loginMoodSticker = document.querySelector<HTMLElement>("#login-mood-sticker");
const loginMoodAvatar = document.querySelector<HTMLImageElement>("#login-mood-avatar");
const loginMoodText = document.querySelector<HTMLElement>("#login-mood-text");
const ordersList = document.querySelector("#orders-list");
const ordersSignInButton = document.querySelector<HTMLButtonElement>("#orders-signin");
const authEnvironmentNote = document.querySelector("#auth-environment-note");
const authFormPanel = document.querySelector<HTMLElement>("#auth-form-panel");
const openLoginButton = document.querySelector<HTMLButtonElement>("#open-login");
const openLoginIcon = openLoginButton?.querySelector<HTMLElement>("span:first-child");
const drawerAvatar = document.querySelector<HTMLElement>(".drawer-avatar");
const logoutButton = document.querySelector<HTMLButtonElement>("#logout-button");
const pageParams = new URLSearchParams(window.location.search);
const isSearchPage = window.location.pathname === "/search.html";
const isProductPage = window.location.pathname === "/product.html";
const isOrdersPage = window.location.pathname === "/orders.html";
const isLoginPage = window.location.pathname === "/login.html";
const isDeliveryPage = window.location.pathname === "/delivery.html";
let loginTrigger: HTMLElement | null = null;
let menuTrigger: HTMLElement | null = null;

if (heroVideo && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    heroVideo.pause();
}

if (isSearchPage) {
    document.body.classList.add("search-page");
    searchInput.value = pageParams.get("q") || "";
}
if (isProductPage) {
    document.body.classList.add("product-page");
    productDetailPage.hidden = false;
    (document.querySelector("#flavours") as HTMLElement).hidden = true;
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

function getProductDetailUrl(product, visualFile = "") {
    const params = new URLSearchParams({ id: product.product_id });
    if (ARTISAN_VISUAL_FILES.has(visualFile)) params.set("visual", visualFile);
    return `/product.html?${params}`;
}

function getSafeNextUrl(): string {
    const rawNext = pageParams.get("next");
    if (!rawNext || !rawNext.startsWith("/") || rawNext.startsWith("//") || rawNext.startsWith("/login.html")) {
        return "/";
    }
    return rawNext;
}

function showProductDetailError(title: string, message: string) {
    if (productDetailLoading) productDetailLoading.hidden = true;
    if (productDetailError) {
        productDetailError.hidden = false;
        if (productDetailErrorTitle) productDetailErrorTitle.textContent = title;
        if (productDetailErrorMessage) productDetailErrorMessage.textContent = message;
    } else if (productDetailLoading) {
        productDetailLoading.hidden = false;
        productDetailLoading.textContent = message;
    }
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, { credentials: "same-origin", ...options });
    const contentType = response.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
        throw new Error("The server returned an unexpected response.");
    }

    let payload;
    try {
        payload = await response.json();
    } catch {
        throw new Error("The server returned invalid JSON.");
    }
    if (!response.ok) {
        throw new Error(payload.error || `Request failed with status ${response.status}`);
    }
    return payload;
}

function postJson(url, payload) {
    return apiRequest(url, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(payload)
    });
}

function formatPrice(amount) {
    return `₹${Number(amount).toLocaleString("en-IN")}`;
}

function formatDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Date unavailable";
    return new Intl.DateTimeFormat("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
    }).format(date);
}

function buildDeliveryVerifyUrl(orderNumber?: string, customerPhone?: string): string {
    const params = new URLSearchParams();
    if (orderNumber) params.set("order", orderNumber);
    if (customerPhone) params.set("phone", customerPhone);
    const qs = params.toString();
    return qs ? `/delivery.html?${qs}` : "/delivery.html";
}

function renderOrderOtpSection(order: Order): string {
    if (order.status === "cancelled") return "";
    if (order.otpVerified) {
        return `
            <div class="delivery-otp-box is-verified">
                <span class="otp-verified-badge">✓ Delivery OTP Verified</span>
                ${order.customerPhone ? `<span class="delivery-otp-phone">Mobile: ${escapeHtml(order.customerPhone)}</span>` : ""}
            </div>
        `;
    }
    if (order.deliveryOtp) {
        const verifyUrl = buildDeliveryVerifyUrl(order.orderNumber, order.customerPhone);
        return `
            <div class="delivery-otp-box">
                <div class="delivery-otp-details">
                    <strong class="delivery-otp-label">Delivery OTP: ${escapeHtml(order.deliveryOtp)}</strong>
                    ${order.customerPhone ? `<span class="delivery-otp-phone">Mobile: ${escapeHtml(order.customerPhone)}</span>` : ""}
                </div>
                <a class="rider-otp-link" href="${escapeHtml(verifyUrl)}">Rider OTP Check 🛵</a>
            </div>
        `;
    }
    return "";
}

function renderOrders(orders) {
    if (!ordersList) return;
    const historySummary = document.querySelector<HTMLElement>("#shopping-history-summary");

    if (ordersSignInButton) ordersSignInButton.hidden = Boolean(currentUser);
    if (!currentUser) {
        if (historySummary) historySummary.hidden = true;
        ordersList.innerHTML = '<p class="orders-empty">Sign in to see your shopping history and live delivery timeline.</p>';
        return;
    }
    if (!orders.length) {
        if (historySummary) historySummary.hidden = true;
        ordersList.innerHTML = '<p class="orders-empty">No orders yet. Your shopping history will appear here.</p>';
        return;
    }

    if (historySummary) {
        const totalSpent = orders.reduce((sum, order) => sum + (order.totalInr || 0), 0);
        const totalUnits = orders.reduce(
            (sum, order) => sum + (order.items || []).reduce((n, item) => n + (item.quantity || 0), 0),
            0
        );
        historySummary.hidden = false;
        historySummary.innerHTML = `
            <div class="history-stat-card"><span>Total Orders</span><strong>${orders.length}</strong></div>
            <div class="history-stat-card"><span>Items Ordered</span><strong>${totalUnits}</strong></div>
            <div class="history-stat-card"><span>Total Spent</span><strong>${formatPrice(totalSpent)}</strong></div>
        `;
    }

    ordersList.innerHTML = orders.map((order) => {
        const isCancelled = order.status === "cancelled";
        const tracking = order.tracking;
        if (!tracking || !Array.isArray(tracking.timeline)) {
            return `
                <article class="order-card${isCancelled ? " is-cancelled" : ""}">
                    <header class="order-card-heading">
                        <div>
                            <span class="order-number-row">
                                <strong>${escapeHtml(order.orderNumber)}</strong>
                                ${isCancelled ? '<span class="order-cancelled-badge">Cancelled</span>' : ""}
                            </span>
                            <span>Placed ${formatDate(order.createdAt)}</span>
                        </div>
                        <strong>${formatPrice(order.totalInr)}</strong>
                    </header>
                    ${renderOrderOtpSection(order)}
                    <p class="orders-error">Tracking information is unavailable for this order.</p>
                </article>
            `;
        }

        const formatTime = (value: string) => new Date(value).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
        const currentMilestone = tracking.timeline.find((milestone) => milestone.status === tracking.status);
        const statusLabel = isCancelled ? "Cancelled" : (currentMilestone?.label || "Status unavailable");
        const estimateLabel = isCancelled ? "Order cancelled · Stock restored" : tracking.estimateLabel;
        const deliveryRange = isCancelled
            ? "No dispatch scheduled"
            : tracking.status === "delivered"
                ? `Delivered at ${formatTime(tracking.estimatedDeliveryEnd)}`
                : `Arriving ${formatTime(tracking.estimatedDeliveryStart)} – ${formatTime(tracking.estimatedDeliveryEnd)}`;
        const itemMarkup = (order.items || []).map((item) => `
            <li>
                <span>${escapeHtml(item.name)} · ${escapeHtml(item.sizeLabel)} × ${item.quantity}</span>
                <strong>${formatPrice(item.lineTotalInr ?? item.unitPriceInr * item.quantity)}</strong>
            </li>
        `).join("");
        const timelineMarkup = tracking.timeline.map((milestone) => `
            <li class="order-milestone ${milestone.completed ? "complete" : ""} ${!isCancelled && milestone.status === tracking.status ? "current" : ""}">
                <span class="timeline-marker" aria-hidden="true"></span>
                <div>
                    <strong>${escapeHtml(milestone.label)}</strong>
                    <span>${formatTime(milestone.scheduledAt)}</span>
                    <p>${escapeHtml(milestone.detail)}</p>
                </div>
            </li>
        `).join("");

        const addressDisplay = order.deliveryAddress
            ? `${order.deliveryAddress}${order.deliveryPincode ? ` · ${order.deliveryPincode}` : ""}`
            : (order.deliveryPincode ? `Pincode · ${order.deliveryPincode}` : "");

        return `
            <article class="order-card${isCancelled ? " is-cancelled" : ""}">
                <header class="order-card-heading">
                    <div>
                        <span class="order-number-row">
                            <strong>${escapeHtml(order.orderNumber)}</strong>
                            ${isCancelled ? '<span class="order-cancelled-badge">Cancelled</span>' : ""}
                        </span>
                        <span>Placed ${formatDate(order.createdAt)}</span>
                    </div>
                    <strong>${formatPrice(order.totalInr)}</strong>
                </header>
                <p class="order-current-status"><span>Current status · ${escapeHtml((order.paymentMethod || "upi").toUpperCase())}</span><strong>${escapeHtml(statusLabel)}</strong></p>
                <p class="order-estimate"><strong>${escapeHtml(estimateLabel)}</strong><span>${deliveryRange}</span></p>
                ${addressDisplay ? `<p class="order-delivery-address">Delivering to: ${escapeHtml(addressDisplay)}</p>` : ""}
                ${renderOrderOtpSection(order)}
                <ul class="order-items">${itemMarkup}</ul>
                <ol class="order-timeline" aria-label="Express order progress">${timelineMarkup}</ol>
                <div class="order-card-actions">
                    ${order.canCancel && !isCancelled
                        ? `<button class="cancel-order-button" type="button" data-cancel-order-id="${escapeHtml(order.orderId)}">Cancel order</button>`
                        : ""}
                    <button class="reorder-button" type="button" data-reorder-index="${orders.indexOf(order)}">Buy again 🛒</button>
                </div>
            </article>
        `;
    }).join("");
}

function getSelectedVariant(product) {
    return product.variants.find((variant) => variant.size_label === "Regular tub")
        || product.variants[0];
}

function renderArtisanGallery() {
    if (!artisanPhotoStrip) return;

    for (const card of artisanPhotoStrip.querySelectorAll<HTMLElement>(".artisan-photo-card")) {
        if (!card.dataset.artisanProductId) continue;
        const product = cartCatalog.find((item) => item.product_id === card.dataset.artisanProductId);
        const links = card.querySelectorAll<HTMLAnchorElement>("[data-artisan-link]");

        if (!product) {
            links.forEach((link) => {
                link.removeAttribute("href");
                link.setAttribute("aria-disabled", "true");
            });
            console.error(`Artisan visual has no FrostBite product match: ${card.dataset.artisanProductId}`);
            continue;
        }

        const imagePath = card.querySelector("img").getAttribute("src");
        const visualFile = imagePath.startsWith("assets/artisan-catalog/")
            ? imagePath.slice("assets/artisan-catalog/".length)
            : "";
        const productUrl = getProductDetailUrl(product, visualFile);
        links.forEach((link) => {
            link.href = productUrl;
            link.removeAttribute("aria-disabled");
            link.setAttribute("aria-label", `View ${product.name} product details`);
        });
    }
}

function renderProductDetailPage() {
    if (!isProductPage) return;

    const productId = pageParams.get("id");
    const product = cartCatalog.find((item) => item.product_id === productId);
    const layout = document.querySelector<HTMLElement>("#product-detail-layout");
    const accordions = document.querySelector<HTMLElement>("#product-detail-accordions");
    const recommendations = document.querySelector("#flavours");

    if (!product) {
        const notFoundTitle = productId ? "Flavour not found" : "Choose a flavour";
        const notFoundMessage = productId
            ? "That flavour could not be found in our catalogue."
            : "No flavour was selected. Choose one from the home page gallery.";
        layout.hidden = true;
        accordions.hidden = true;
        showProductDetailError(notFoundTitle, notFoundMessage);
        document.querySelector("#product-detail-title").textContent = notFoundTitle;
        document.querySelector("#product-detail-breadcrumb").textContent = notFoundTitle;
        document.title = `${notFoundTitle} | FrostBite Creamery`;
        return;
    }

    const visualFile = pageParams.get("visual");
    const mappedImage = PRODUCT_IMAGES[product.product_id] || getRepresentativeImage(product.product_id);
    const imageSrc = ARTISAN_VISUAL_FILES.has(visualFile)
        ? `assets/artisan-catalog/${visualFile}`
        : mappedImage.src;
    const selectedVariant = getSelectedVariant(product);
    const categoryName = CATEGORY_LABELS[product.category_id] || "Ice cream";
    const productImage = document.querySelector<HTMLImageElement>("#product-detail-image");
    const variantSelect = document.querySelector("#product-detail-variant");
    const productAddButton = document.querySelector<HTMLButtonElement>("#product-detail-add");
    const list = (items) => Array.isArray(items) && items.length
        ? items.map(escapeHtml).join(", ")
        : "Not listed";

    productImage.src = imageSrc;
    productImage.alt = `${product.name} ice cream`;
    document.querySelector("#product-detail-breadcrumb").textContent = product.name;
    document.querySelector("#product-detail-category").textContent = categoryName;
    document.querySelector("#product-detail-title").textContent = product.name;
    document.querySelector("#product-detail-profile").textContent = product.flavor_profile;
    document.querySelector("#product-detail-description").textContent = product.description;
    document.querySelector<HTMLAnchorElement>("#product-detail-category-link").href =
        `/search.html?category=${encodeURIComponent(product.category_id)}`;
    document.querySelector<HTMLAnchorElement>("#product-detail-category-link").textContent = `Browse ${categoryName} flavours`;
    document.querySelector("#product-detail-highlights").innerHTML = `
        <span>${escapeHtml(categoryName)}</span>
        <span>${product.variants.length} size options</span>
    `;
    variantSelect.innerHTML = product.variants.map((variant) => `
        <option value="${escapeHtml(variant.variant_id)}" ${variant.variant_id === selectedVariant.variant_id ? "selected" : ""}>
            ${escapeHtml(variant.size_label)} · ${variant.quantity_ml} ml · ${formatPrice(variant.price_inr)}
        </option>
    `).join("");

    const highlightList = document.querySelector("#product-detail-highlight-list");
    highlightList.innerHTML = [
        `Category: ${categoryName}`,
        `Flavor notes: ${product.flavor_profile}`,
        `Available sizes: ${product.variants.length}`
    ].map((item) => `<li>${escapeHtml(item)}</li>`).join("");
    document.querySelector("#product-detail-item-details").innerHTML = `
        <p><strong>Description:</strong> ${escapeHtml(product.description)}</p>
        <p><strong>Ingredients:</strong> ${list(product.ingredients)}</p>
        <p><strong>Allergens:</strong> ${list(product.allergens)}</p>
        <p><strong>Dietary tags:</strong> ${list(product.dietary_tags)}</p>
    `;
    document.querySelector("#product-detail-measurements").innerHTML = product.variants.map((variant) => `
        <li><strong>${escapeHtml(variant.size_label)}</strong><span>${variant.quantity_ml} ml · ${formatPrice(variant.price_inr)}</span></li>
    `).join("");

    const updateSelectedVariant = (variant) => {
        document.querySelector("#product-detail-price").textContent = formatPrice(variant.price_inr);
        document.querySelector("#product-detail-stock").textContent = variant.stock_qty > 0
            ? "In stock"
            : "Out of stock";
        productAddButton.dataset.productId = product.product_id;
        productAddButton.dataset.variantId = variant.variant_id;
        productAddButton.disabled = variant.stock_qty <= 0;
        productAddButton.textContent = variant.stock_qty > 0 ? "Add to cart" : "Sold out";
    };

    updateSelectedVariant(selectedVariant);
    productDetailLoading.hidden = true;
    if (productDetailError) productDetailError.hidden = true;
    layout.hidden = false;
    accordions.hidden = false;
    (recommendations as HTMLElement).hidden = false;
    const catalogTitle = document.querySelector("#catalog-title");
    const recommendationTitle = document.createElement("h2");
    recommendationTitle.id = "catalog-title";
    recommendationTitle.textContent = "You might also like";
    catalogTitle.replaceWith(recommendationTitle);
    document.querySelector(".catalog-note").textContent =
        `A few more ${categoryName.toLowerCase()} flavours you may enjoy. Choose an image or name to view its product page.`;
    products = cartCatalog.filter((item) =>
        item.product_id !== product.product_id && item.category_id === product.category_id
    ).concat(cartCatalog.filter((item) =>
        item.product_id !== product.product_id && item.category_id !== product.category_id
    )).slice(0, 6);
    totalProducts = products.length;
    renderCatalog();
    document.title = `${product.name} | FrostBite Creamery`;
}

function getRepresentativeImage(identifier: string) {
    const hash = Array.from(identifier).reduce((sum, character) => sum + character.charCodeAt(0), 0);
    return REPRESENTATIVE_IMAGES[hash % REPRESENTATIVE_IMAGES.length];
}

function renderProductCard(product) {
    const productImage = PRODUCT_IMAGES[product.product_id];
    const image = productImage || getRepresentativeImage(product.product_id);
    const artStyle = productImage ? productImage.style : "representative";
    const imageAlt = productImage
        ? image.alt
        : "Generic ice cream sample; not specific to this flavour.";
    const productUrl = getProductDetailUrl(product);
    const artContent = `
        <a class="product-photo-link" href="${productUrl}" aria-label="View ${escapeHtml(product.name)} details">
            <img class="product-photo" src="${image.src}" alt="${imageAlt}" loading="lazy" decoding="async">
        </a>
    `;
    const ratingInfo = PRODUCT_RATINGS[product.product_id];
    const badgeText = ratingInfo?.isNew
        ? "New arrival"
        : FEATURED_IDS.has(product.product_id)
            ? "Customer favourite"
            : product.seasonal ? "Seasonal flavour" : CATEGORY_LABELS[product.category_id] || "Freshly scooped";
    const ratingMarkup = ratingInfo
        ? `<p class="product-rating" aria-label="Rated ${ratingInfo.rating} out of 5 from ${ratingInfo.count} reviews"><span aria-hidden="true">★★★★★</span> ${ratingInfo.rating} (${ratingInfo.count})</p>`
        : "";
    const variants = product.variants || [];
    const selectedVariant = getSelectedVariant(product);
    const options = variants.map((variant) => `
        <option value="${escapeHtml(variant.variant_id)}" ${variant.variant_id === selectedVariant.variant_id ? "selected" : ""}>
            ${escapeHtml(variant.size_label)} · ${variant.quantity_ml} ml · ${formatPrice(variant.price_inr)}
        </option>
    `).join("");
    const stockText = selectedVariant.stock_qty > 0
        ? "In stock"
        : "Out of stock";
    const renderList = (items) => Array.isArray(items) && items.length
        ? items.map(escapeHtml).join(", ")
        : "Not listed";

    return `
        <article class="product-card" data-product-id="${escapeHtml(product.product_id)}">
            <div class="product-art ${artStyle}">
                ${artContent}
                <span class="badge">${badgeText}</span>
                ${productImage ? "" : '<span class="representative-label">Generic sample</span>'}
            </div>
            <div class="product-info">
                <p>${escapeHtml(CATEGORY_LABELS[product.category_id] || "Ice cream").toUpperCase()}</p>
                <h3><a class="product-title-link" href="${productUrl}">${escapeHtml(product.name)}</a></h3>
                ${ratingMarkup}
                <p class="product-flavor">${escapeHtml(product.flavor_profile || product.description)}</p>
                <p class="product-description">${escapeHtml(product.description)}</p>
                <details class="product-details">
                    <summary>Ingredients & dietary info</summary>
                    <p><strong>Ingredients:</strong> ${renderList(product.ingredients)}</p>
                    <p><strong>Allergens:</strong> ${renderList(product.allergens)}</p>
                    <p><strong>Dietary tags:</strong> ${renderList(product.dietary_tags)}</p>
                </details>
                <div class="variant-control">
                    <label>
                        Size
                        <select class="variant-select" aria-label="Choose size for ${escapeHtml(product.name)}">
                            ${options}
                        </select>
                    </label>
                    <span class="stock-status">${stockText}</span>
                </div>
                <div class="product-footer">
                    <strong class="product-price">${formatPrice(selectedVariant.price_inr)}</strong>
                    <button class="add-button" type="button"
                        data-product-id="${escapeHtml(product.product_id)}"
                        data-variant-id="${escapeHtml(selectedVariant.variant_id)}"
                        data-price="${selectedVariant.price_inr}"
                        ${selectedVariant.stock_qty <= 0 ? "disabled" : ""}>
                        ${selectedVariant.stock_qty > 0 ? 'Add <span>+</span>' : "Sold out"}
                    </button>
                </div>
            </div>
        </article>
    `;
}

function addRepresentativeCollectionImages() {
    document.querySelectorAll<HTMLElement>(".collection-tile[data-collection-search]").forEach((tile) => {
        const artwork = tile.querySelector(".collection-art");
        if (!artwork || artwork.querySelector("img")) return;

        const sample = getRepresentativeImage(tile.dataset.collectionSearch);
        const image = document.createElement("img");
        image.src = sample.src;
        image.alt = "";
        artwork.replaceChildren(image);
        artwork.classList.add("collection-art-sample");
    });
}

function renderCatalog() {
    if (products.length === 0) {
        productGrid.innerHTML = `
            <div class="empty-state-card empty-search-state">
                <img class="mascot-art empty-state-mascot" src="assets/avatars/thinking.webp" alt="Frosty thinking with a question mark because no flavours matched" width="160" height="160" loading="lazy" decoding="async">
                <div class="empty-state-copy">
                    <h3>No matching scoops found</h3>
                    <p>No flavours match your search right now. Try another keyword or browse all flavours.</p>
                    <button class="button button-outline" type="button" data-reset-search>Show all flavours</button>
                </div>
            </div>
        `;
    } else {
        productGrid.innerHTML = products.map(renderProductCard).join("");
    }
    catalogStatus.textContent = totalProducts === 0
        ? "No flavours match your search. Try another flavour or category."
        : `Showing ${products.length} of ${totalProducts} flavours`;
    loadMoreButton.hidden = products.length >= totalProducts;
}

addRepresentativeCollectionImages();

function updateCategoryNavigation() {
    document.querySelectorAll<HTMLElement>("[data-category-nav]").forEach((button) => {
        const isActive = button.dataset.categoryNav === categorySelect.value;
        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });

    document.querySelectorAll<HTMLElement>("[data-drawer-category]").forEach((button) => {
        const isActive = button.dataset.drawerCategory === categorySelect.value;
        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

async function loadCategories() {
    try {
        const response = await fetch("/api/categories");
        if (!response.ok) {
            throw new Error(`Category request failed with status ${response.status}`);
        }
        const payload = await response.json();
        if (!Array.isArray(payload.categories)) {
            throw new Error("The category API returned an invalid response.");
        }

        for (const category of payload.categories) {
            const option = document.createElement("option");
            option.value = category.category_id;
            option.textContent = category.name;
            categorySelect.append(option);

            const button = document.createElement("button");
            button.className = "drawer-link";
            button.type = "button";
            button.dataset.drawerCategory = category.category_id;
            button.innerHTML = `${escapeHtml(category.name)} <span aria-hidden="true">›</span>`;
            document.querySelector("#drawer-categories").append(button);
        }

        categorySelect.value = pageParams.get("category") || "";
        updateCategoryNavigation();
    } catch (error) {
        console.error("Could not load FrostBite categories:", error);
        throw error;
    }
}

async function loadCartCatalog() {
    const payload = await apiRequest("/api/products?limit=100");
    if (!Array.isArray(payload.products) || !Number.isInteger(payload.total) || payload.total > 100) {
        throw new Error("The catalog API returned an invalid cart catalog.");
    }

    cartCatalog = payload.products;
    cartVariantsById = new Map();
    for (const product of cartCatalog) {
        for (const variant of product.variants) {
            cartVariantsById.set(variant.variant_id, { product, variant });
        }
    }
    renderArtisanGallery();
}

function setCartStatus(message, type = "") {
    if (!cartStatus) return;
    cartStatus.textContent = message;
    cartStatus.classList.toggle("error", type === "error");
    cartStatus.classList.toggle("success", type === "success");
}

function replaceCartItems(items) {
    cart.splice(0, cart.length, ...items);
    renderCart();
}

function serializeCart() {
    return cart.map((item) => ({
        variantId: item.variantId,
        quantity: item.quantity
    }));
}

function saveGuestCart() {
    try {
        localStorage.setItem(GUEST_CART_STORAGE_KEY, JSON.stringify(serializeCart()));
        return true;
    } catch (error) {
        setCartStatus("This browser could not save your guest cart. Sign in to sync it.", "error");
        console.error("Could not save the FrostBite guest cart:", error);
        return false;
    }
}

function hydrateGuestCart() {
    let savedItems;
    try {
        const savedCart = localStorage.getItem(GUEST_CART_STORAGE_KEY);
        if (!savedCart) return;
        savedItems = JSON.parse(savedCart);
    } catch (error) {
        setCartStatus("The saved guest cart could not be read. Clear this browser's site data to reset it.", "error");
        console.error("Could not read the FrostBite guest cart:", error);
        return;
    }

    if (!Array.isArray(savedItems)) {
        setCartStatus("The saved guest cart has an invalid format.", "error");
        return;
    }

    const quantities = new Map();
    let invalidItems = false;
    for (const item of savedItems) {
        if (typeof item?.variantId !== "string"
            || !Number.isSafeInteger(item.quantity) || item.quantity < 1 || item.quantity > 20) {
            invalidItems = true;
            continue;
        }
        quantities.set(item.variantId, (quantities.get(item.variantId) || 0) + item.quantity);
    }

    const hydratedItems = [];
    for (const [variantId, quantity] of quantities) {
        const details = cartVariantsById.get(variantId);
        if (!details || quantity > Math.min(20, details.variant.stock_qty)) {
            invalidItems = true;
            continue;
        }
        hydratedItems.push({
            variantId,
            productId: details.product.product_id,
            name: details.product.name,
            sizeLabel: details.variant.size_label,
            quantityMl: details.variant.quantity_ml,
            unitPriceInr: details.variant.price_inr,
            quantity,
            stockQty: details.variant.stock_qty
        });
    }

    replaceCartItems(hydratedItems);
    if (invalidItems) {
        setCartStatus("Some saved items were no longer available and have been removed.", "error");
        saveGuestCart();
    }
}

async function loadCatalog(append = false) {
    if (catalogRequest) catalogRequest.abort();
    catalogRequest = new AbortController();
    const requestVersion = ++catalogRequestVersion;
    const offset = append ? products.length : 0;
    const params = new URLSearchParams({
        search: searchInput.value.trim(),
        category: categorySelect.value,
        limit: String(PAGE_SIZE),
        offset: String(offset)
    });

    catalogStatus.classList.remove("error");
    catalogStatus.textContent = searchInput.value.trim() ? "Searching flavours..." : "Loading flavours...";
    loadMoreButton.disabled = true;

    try {
        const response = await fetch(`/api/products?${params}`, { signal: catalogRequest.signal });
        const payload = await response.json();
        if (!response.ok) {
            throw new Error(payload.error || `Catalog request failed with status ${response.status}`);
        }
        if (!Array.isArray(payload.products) || !Number.isInteger(payload.total)) {
            throw new Error("The catalog API returned an invalid response.");
        }
        if (requestVersion !== catalogRequestVersion) return;

        products = append ? products.concat(payload.products) : payload.products;
        totalProducts = payload.total;
        renderCatalog();
    } catch (error) {
        if (error.name === "AbortError") return;
        if (requestVersion !== catalogRequestVersion) return;
        catalogStatus.classList.add("error");
        catalogStatus.textContent = `Could not load flavours: ${error.message}`;
        productGrid.replaceChildren();
        loadMoreButton.hidden = true;
        console.error("Could not load FrostBite catalog:", error);
    } finally {
        if (requestVersion === catalogRequestVersion) loadMoreButton.disabled = false;
    }
}

function openCart() {
    cartOverlay.classList.add("open");
    cartOverlay.setAttribute("aria-hidden", "false");
}

function closeCart() {
    if (!cartOverlay) return;
    cartOverlay.classList.remove("open");
    cartOverlay.setAttribute("aria-hidden", "true");
}

function renderCart() {
    if (!cartCount || !cartTotal || !cartItems || !checkoutButton) return;
    const totalInr = cart.reduce((sum, item) => item.unitPriceInr * item.quantity + sum, 0);
    cartCount.textContent = String(cart.reduce((sum, item) => sum + item.quantity, 0));
    cartTotal.textContent = formatPrice(totalInr);
    checkoutButton.disabled = cartBusy || cart.length === 0;
    if (clearCartButton) {
        clearCartButton.hidden = cart.length === 0;
        clearCartButton.disabled = cartBusy || cart.length === 0;
    }

    const freeShippingText = document.querySelector("#cart-free-shipping-text");
    const progressBar = document.querySelector<HTMLElement>("#cart-eta-progress-bar");
    if (freeShippingText && progressBar) {
        const remaining = Math.max(0, 499 - totalInr);
        const eta = getCurrentEta();
        freeShippingText.textContent = remaining === 0
            ? `🎉 You unlocked FREE ${eta.minMinutes}–${eta.maxMinutes} min express delivery!`
            : `Add ${formatPrice(remaining)} more for FREE express delivery`;
        progressBar.style.width = `${Math.min(100, Math.round((totalInr / 499) * 100))}%`;
    }

    if (cart.length === 0) {
        cartItems.innerHTML = `
            <div class="empty-cart-state">
                <img class="mascot-art empty-cart-mascot" src="assets/mascot/frosty-sad.webp" alt="Frosty looking wistful beside an empty cone" width="136" height="136" loading="lazy" decoding="async">
                <p class="empty-cart">Your cart is feeling a little empty.</p>
            </div>
        `;
        return;
    }

    cartItems.innerHTML = cart.map((item) => `
        <article class="cart-row" data-variant-id="${escapeHtml(item.variantId)}">
            <div class="cart-item-details">
                <strong>${escapeHtml(item.name)}</strong>
                <span>${escapeHtml(item.sizeLabel)} · ${item.quantityMl} ml</span>
                <span>${formatPrice(item.unitPriceInr)} each</span>
            </div>
            <div class="cart-row-actions">
                <strong class="cart-line-total">${formatPrice(item.unitPriceInr * item.quantity)}</strong>
                <div class="cart-quantity-control" aria-label="Quantity for ${escapeHtml(item.name)}">
                    <button type="button" data-cart-action="decrease" aria-label="Decrease quantity of ${escapeHtml(item.name)}" ${cartBusy || item.quantity <= 1 ? "disabled" : ""}>−</button>
                    <span>${item.quantity}</span>
                    <button type="button" data-cart-action="increase" aria-label="Increase quantity of ${escapeHtml(item.name)}" ${cartBusy || item.quantity >= Math.min(20, item.stockQty) ? "disabled" : ""}>+</button>
                </div>
                <button class="cart-remove" type="button" data-cart-action="remove" ${cartBusy ? "disabled" : ""}>Remove</button>
            </div>
        </article>
    `).join("");
}

function copyCart() {
    return cart.map((item) => ({ ...item }));
}

async function commitCartChange(previousCart) {
    if (!currentUser) {
        if (saveGuestCart()) setCartStatus("Cart saved in this browser.", "success");
        renderCart();
        return;
    }

    cartBusy = true;
    renderCart();
    try {
        const payload = await postJson("/api/cart", { items: serializeCart() });
        replaceCartItems(payload.items);
        setCartStatus("Cart saved to your account.", "success");
    } catch (error) {
        replaceCartItems(previousCart);
        setCartStatus(`Cart was not saved: ${error.message}`, "error");
        console.error("Could not save the FrostBite account cart:", error);
    } finally {
        cartBusy = false;
        renderCart();
    }
}

const paymentDesk = document.querySelector<HTMLElement>("#payment-desk");
const paymentDeskAmount = document.querySelector<HTMLElement>("#payment-desk-amount");
const paymentDeskBreakdown = document.querySelector<HTMLElement>("#payment-desk-breakdown");
const paymentPhoneInput = document.querySelector<HTMLInputElement>("#payment-phone");
const paymentAddressLineInput = document.querySelector<HTMLInputElement>("#payment-address-line");
const paymentAreaInput = document.querySelector<HTMLInputElement>("#payment-area");
const paymentPincodeInput = document.querySelector<HTMLInputElement>("#payment-pincode");
const paymentUpiFields = document.querySelector<HTMLElement>("#payment-upi-fields");
const paymentCardFields = document.querySelector<HTMLElement>("#payment-card-fields");
const paymentCodFields = document.querySelector<HTMLElement>("#payment-cod-fields");
const paymentUpiInput = document.querySelector<HTMLInputElement>("#payment-upi-id");
const paymentCardNumber = document.querySelector<HTMLInputElement>("#payment-card-number");
const paymentCardExpiry = document.querySelector<HTMLInputElement>("#payment-card-expiry");
const paymentCardCvv = document.querySelector<HTMLInputElement>("#payment-card-cvv");
const paymentCodConfirm = document.querySelector<HTMLInputElement>("#payment-cod-confirm");
const errorPhone = document.querySelector<HTMLElement>("#error-phone");
const errorAddress = document.querySelector<HTMLElement>("#error-address");
const errorPincode = document.querySelector<HTMLElement>("#error-pincode");
const errorUpiId = document.querySelector<HTMLElement>("#error-upi-id");
const errorCardNumber = document.querySelector<HTMLElement>("#error-card-number");
const errorCardExpiry = document.querySelector<HTMLElement>("#error-card-expiry");
const errorCardCvv = document.querySelector<HTMLElement>("#error-card-cvv");
const errorCodConfirm = document.querySelector<HTMLElement>("#error-cod-confirm");
const paymentSubmitButton = document.querySelector<HTMLButtonElement>("#payment-submit-button");
const paymentBackButton = document.querySelector<HTMLButtonElement>("#payment-back-button");

const UPI_ID_PATTERN = /^[a-zA-Z0-9._-]{2,256}@[a-zA-Z]{2,64}$/;
const EXPIRY_MMYY_PATTERN = /^(0[1-9]|1[0-2])\/\d{2}$/;
const PHONE_10_DIGIT_PATTERN = /^[6-9]\d{9}$/;
const PINCODE_PATTERN = /^[1-9]\d{5}$/;
const EXPRESS_HUB_PINCODES = new Set([
    "400053", "400093", "400058", "400069", "400047", "400049", "400059", "400061", "400072"
]);

/** Estimate delivery ETA window and zone label for a 6-digit Indian pincode. */
function estimateEtaForPincode(pincode?: string): { minMinutes: number; maxMinutes: number; zone: string } {
    const pin = (pincode || "").trim();
    if (!PINCODE_PATTERN.test(pin)) {
        return { minMinutes: 15, maxMinutes: 20, zone: "Mumbai · 400053" };
    }
    if (EXPRESS_HUB_PINCODES.has(pin)) {
        return { minMinutes: 15, maxMinutes: 20, zone: "Andheri Express Hub" };
    }
    if (/^4000\d{2}$/.test(pin)) {
        return { minMinutes: 18, maxMinutes: 25, zone: "Mumbai Suburban Zone" };
    }
    if (/^400\d{3}$/.test(pin)) {
        return { minMinutes: 22, maxMinutes: 30, zone: "Mumbai Metro Zone" };
    }
    if (/^(?:401|410)\d{3}$/.test(pin)) {
        return { minMinutes: 28, maxMinutes: 38, zone: "MMR Extended Zone" };
    }
    return { minMinutes: 30, maxMinutes: 45, zone: "Regional Cold-Chain Zone" };
}

/** Resolve the active user's delivery ETA window from profile metadata or pincode fallback. */
function getCurrentEta(): { minMinutes: number; maxMinutes: number; zone: string } {
    if (
        currentUser?.eta
        && typeof currentUser.eta.minMinutes === "number"
        && typeof currentUser.eta.maxMinutes === "number"
    ) {
        return currentUser.eta;
    }
    if (currentUser?.pincode && PINCODE_PATTERN.test(currentUser.pincode.trim())) {
        return estimateEtaForPincode(currentUser.pincode);
    }
    return { minMinutes: 15, maxMinutes: 20, zone: "Mumbai" };
}

/** Validate a flat or street delivery address line. */
function validateAddressLine(val: string): string | null {
    const trimmed = val.trim();
    if (!trimmed) {
        return "Enter your flat or street delivery address.";
    }
    if (trimmed.length < 4) {
        return "Enter at least 4 characters for your delivery address.";
    }
    return null;
}

/** Validate a 6-digit Indian delivery pincode (cannot start with 0). */
function validatePincode(val: string): string | null {
    const trimmed = val.trim();
    if (!trimmed) {
        return "Enter your 6-digit delivery pincode.";
    }
    if (!PINCODE_PATTERN.test(trimmed)) {
        return "Enter a valid 6-digit pincode (e.g. 400053).";
    }
    return null;
}

/** Update the live ETA preview banner inside the address dialog. */
function updateAddressEtaPreview(
    rawPincode: string,
    explicitEta?: { minMinutes: number; maxMinutes: number; zone: string } | null
) {
    if (!addressEtaPreview) return;
    const pin = rawPincode.trim();
    if (!PINCODE_PATTERN.test(pin)) {
        addressEtaPreview.textContent = "Enter a valid 6-digit pincode (e.g. 400053) to preview live delivery ETA.";
        addressEtaPreview.classList.add("is-pending");
        return;
    }
    const eta = explicitEta
        || (currentUser?.pincode === pin && currentUser?.eta ? currentUser.eta : estimateEtaForPincode(pin));
    const areaLabel = addressAreaInput?.value.trim() || currentUser?.area?.trim() || eta.zone;
    addressEtaPreview.textContent = `⚡ Express ${eta.minMinutes}–${eta.maxMinutes} mins · ${areaLabel} · ${pin}`;
    addressEtaPreview.classList.remove("is-pending");
}

function setAddressSaveStatus(message: string, kind: "success" | "error" | "") {
    if (!addressSaveStatus) return;
    if (!message) {
        addressSaveStatus.hidden = true;
        addressSaveStatus.textContent = "";
        addressSaveStatus.classList.remove("is-success", "is-error");
        return;
    }
    addressSaveStatus.hidden = false;
    addressSaveStatus.textContent = message;
    addressSaveStatus.classList.toggle("is-success", kind === "success");
    addressSaveStatus.classList.toggle("is-error", kind === "error");
}

/** Synchronize saved address fields, header location/ETA, and cart ETA banner from currentUser. */
function syncAddressAndEtaUi(overwriteInputs = false) {
    const hasSavedLocation = Boolean(currentUser?.pincode || currentUser?.area || currentUser?.eta);
    const eta = getCurrentEta();
    const min = eta.minMinutes;
    const max = eta.maxMinutes;
    const savedArea = currentUser?.area?.trim() || "";
    const savedPin = currentUser?.pincode?.trim() || "";

    if (deliveryLocationCopy) {
        const etaLine = deliveryLocationCopy.querySelector("span");
        const locationLine = deliveryLocationCopy.querySelector("strong");
        if (hasSavedLocation && savedPin) {
            if (etaLine) etaLine.textContent = `⚡ Express ${min}–${max} mins`;
            if (locationLine) locationLine.textContent = `${savedArea || "Mumbai"} · ${savedPin}`;
        } else if (hasSavedLocation && savedArea) {
            if (etaLine) etaLine.textContent = `⚡ Express ${min}–${max} mins`;
            if (locationLine) locationLine.textContent = `${savedArea} · 400053`;
        } else {
            if (etaLine) etaLine.textContent = "⚡ Express 18 mins";
            if (locationLine) locationLine.textContent = "Mumbai · 400053";
        }
    }

    if (cartEtaBanner) {
        const cartEtaStrong = cartEtaBanner.querySelector("strong");
        if (cartEtaStrong) {
            if (savedPin || savedArea) {
                const areaText = savedArea || "Mumbai";
                const locationText = savedPin ? `${areaText} · ${savedPin}` : areaText;
                cartEtaStrong.textContent = `⚡ Arriving in ${min}–${max} mins · ${locationText}`;
            } else {
                cartEtaStrong.textContent = `⚡ Arriving in ${min}–${max} mins`;
            }
        }
    }

    const syncInput = (input: HTMLInputElement | null, val: string) => {
        if (!input) return;
        if (overwriteInputs || !input.value.trim()) {
            input.value = val;
        }
    };

    syncInput(addressNameInput, currentUser?.name || "");
    syncInput(addressLineInput, currentUser?.addressLine || "");
    syncInput(addressAreaInput, savedArea);
    syncInput(addressPincodeInput, savedPin);
    syncInput(addressPhoneInput, currentUser?.phone || "");

    syncInput(paymentPhoneInput, currentUser?.phone || "");
    syncInput(paymentAddressLineInput, currentUser?.addressLine || "");
    syncInput(paymentAreaInput, savedArea);
    syncInput(paymentPincodeInput, savedPin);

    updateAddressEtaPreview(addressPincodeInput?.value || savedPin || "", currentUser?.eta || null);
}

function normalizePhone(val: string): string {
    return val.replace(/[\s-]+/g, "").replace(/^\+91/, "");
}

/** Validate Indian 10-digit mobile number after stripping +91, spaces, and hyphens. */
function validatePhone(val: string): string | null {
    const normalized = normalizePhone(val);
    if (!normalized) {
        return "Enter your 10-digit mobile number for delivery OTP.";
    }
    if (!PHONE_10_DIGIT_PATTERN.test(normalized)) {
        return "Enter a valid 10-digit mobile number starting with 6–9.";
    }
    return null;
}

/** Validate a numeric card digit string using the Luhn checksum algorithm. */
function luhnCheck(digits: string): boolean {
    if (!/^\d{2,}$/.test(digits)) return false;
    let sum = 0;
    let shouldDouble = false;
    for (let i = digits.length - 1; i >= 0; i -= 1) {
        let digit = Number(digits[i]);
        if (shouldDouble) {
            digit *= 2;
            if (digit > 9) digit -= 9;
        }
        sum += digit;
        shouldDouble = !shouldDouble;
    }
    return sum % 10 === 0;
}

/** Validate MM/YY card expiry format and ensure it is neither expired nor >20 years ahead. */
function validateExpiryMMYY(val: string): string | null {
    const trimmed = val.trim();
    if (!EXPIRY_MMYY_PATTERN.test(trimmed)) {
        return "Enter card expiry in MM/YY format.";
    }
    const [mmStr, yyStr] = trimmed.split("/");
    const month = Number(mmStr);
    const year = 2000 + Number(yyStr);
    const now = new Date();
    const currentYear = now.getFullYear();
    const currentMonth = now.getMonth() + 1;
    if (year < currentYear || (year === currentYear && month < currentMonth)) {
        return "Card has expired. Enter a future MM/YY date.";
    }
    if (year > currentYear + 20) {
        return "Expiry year cannot be more than 20 years in the future.";
    }
    return null;
}

/** Validate required UPI handle format (e.g. yourname@okaxis). */
function validateUpiId(val: string): string | null {
    const trimmed = val.trim();
    if (!trimmed) {
        return "Enter your UPI ID (e.g. yourname@okaxis).";
    }
    if (!UPI_ID_PATTERN.test(trimmed)) {
        return "Enter a valid UPI ID (e.g. yourname@okaxis).";
    }
    return null;
}

function validateCardNumber(val: string): string | null {
    const digits = val.replace(/\s+/g, "");
    if (!digits) {
        return "Enter your 12–19 digit card number.";
    }
    if (!/^\d{12,19}$/.test(digits)) {
        return "Enter a valid 12–19 digit card number.";
    }
    if (!luhnCheck(digits)) {
        return "Card number is invalid. Please check the digits.";
    }
    return null;
}

function validateCardCvv(val: string): string | null {
    const trimmed = val.trim();
    if (!trimmed) {
        return "Enter your 3 or 4 digit CVV.";
    }
    if (!/^\d{3,4}$/.test(trimmed)) {
        return "Enter a valid 3 or 4 digit CVV.";
    }
    return null;
}

function validateCodConfirm(checked: boolean): string | null {
    return checked
        ? null
        : "Please confirm this express perishable order to pay on delivery.";
}

function setFieldError(input: HTMLElement | null, errorEl: HTMLElement | null, message: string | null) {
    if (input) {
        if (message) {
            input.setAttribute("aria-invalid", "true");
        } else {
            input.removeAttribute("aria-invalid");
        }
    }
    if (errorEl) {
        errorEl.textContent = message || "";
        errorEl.hidden = !message;
    }
}

function clearAllPaymentErrors() {
    setFieldError(paymentPhoneInput, errorPhone, null);
    setFieldError(paymentAddressLineInput, errorAddress, null);
    setFieldError(paymentPincodeInput, errorPincode, null);
    setFieldError(paymentUpiInput, errorUpiId, null);
    setFieldError(paymentCardNumber, errorCardNumber, null);
    setFieldError(paymentCardExpiry, errorCardExpiry, null);
    setFieldError(paymentCardCvv, errorCardCvv, null);
    setFieldError(paymentCodConfirm, errorCodConfirm, null);
}

function validatePaymentFields(method: string): boolean {
    const phoneErr = validatePhone(paymentPhoneInput?.value || "");
    const addressErr = validateAddressLine(paymentAddressLineInput?.value || "");
    const pincodeErr = validatePincode(paymentPincodeInput?.value || "");
    setFieldError(paymentPhoneInput, errorPhone, phoneErr);
    setFieldError(paymentAddressLineInput, errorAddress, addressErr);
    setFieldError(paymentPincodeInput, errorPincode, pincodeErr);

    let methodFocusEl: HTMLElement | null = null;
    let methodErrMsg: string | null = null;

    if (method === "upi") {
        const err = validateUpiId(paymentUpiInput?.value || "");
        setFieldError(paymentUpiInput, errorUpiId, err);
        if (err) {
            methodFocusEl = paymentUpiInput;
            methodErrMsg = err;
        }
    } else if (method === "card") {
        const cardNumErr = validateCardNumber(paymentCardNumber?.value || "");
        const cardExpErr = validateExpiryMMYY(paymentCardExpiry?.value || "");
        const cardCvvErr = validateCardCvv(paymentCardCvv?.value || "");
        setFieldError(paymentCardNumber, errorCardNumber, cardNumErr);
        setFieldError(paymentCardExpiry, errorCardExpiry, cardExpErr);
        setFieldError(paymentCardCvv, errorCardCvv, cardCvvErr);

        const checks: Array<{ el: HTMLInputElement | null; msg: string | null }> = [
            { el: paymentCardNumber, msg: cardNumErr },
            { el: paymentCardExpiry, msg: cardExpErr },
            { el: paymentCardCvv, msg: cardCvvErr }
        ];
        const firstFailure = checks.find((entry) => Boolean(entry.msg));
        if (firstFailure) {
            methodFocusEl = firstFailure.el;
            methodErrMsg = firstFailure.msg || "Check your card details.";
        }
    } else if (method === "cod") {
        const codErr = validateCodConfirm(Boolean(paymentCodConfirm?.checked));
        setFieldError(paymentCodConfirm, errorCodConfirm, codErr);
        if (codErr) {
            methodFocusEl = paymentCodConfirm;
            methodErrMsg = codErr;
        }
    }

    if (phoneErr) {
        paymentPhoneInput?.focus();
        setCartStatus(phoneErr, "error");
        return false;
    }
    if (addressErr) {
        paymentAddressLineInput?.focus();
        setCartStatus(addressErr, "error");
        return false;
    }
    if (pincodeErr) {
        paymentPincodeInput?.focus();
        setCartStatus(pincodeErr, "error");
        return false;
    }
    if (methodErrMsg) {
        methodFocusEl?.focus();
        setCartStatus(methodErrMsg, "error");
        return false;
    }
    return true;
}

function formatPaymentMethodLabel(method?: string): string {
    switch ((method || "upi").toLowerCase()) {
        case "card":
            return "Credit / Debit Card";
        case "cod":
            return "Cash / UPI on Delivery";
        case "upi":
        default:
            return "UPI";
    }
}

function hideOrderReceipt() {
    if (!orderReceipt) return;
    orderReceipt.hidden = true;
    orderReceipt.innerHTML = "";
}

function renderOrderReceipt(order: Order, smsDispatch?: SmsDispatchInfo) {
    if (!orderReceipt) return;
    const itemsMarkup = (order.items || []).map((item) => `
        <li>
            <span>${escapeHtml(item.name)} · ${escapeHtml(item.sizeLabel)} × ${item.quantity}</span>
            <strong>${formatPrice(item.lineTotalInr ?? item.unitPriceInr * item.quantity)}</strong>
        </li>
    `).join("");
    const verifyUrl = buildDeliveryVerifyUrl(order.orderNumber, order.customerPhone);
    const activeEta = getCurrentEta();
    const etaMin = typeof order.etaMinMinutes === "number" ? order.etaMinMinutes : activeEta.minMinutes;
    const etaMax = typeof order.etaMaxMinutes === "number" ? order.etaMaxMinutes : activeEta.maxMinutes;
    const addressSummary = order.deliveryAddress
        ? `${order.deliveryAddress}${order.deliveryPincode ? ` · ${order.deliveryPincode}` : ""}`
        : (order.deliveryPincode ? `Pincode · ${order.deliveryPincode}` : "");
    const smsMessage = typeof smsDispatch?.message === "string" ? smsDispatch.message.trim() : "";
    const smsRecipient = smsDispatch?.to || smsDispatch?.phone || order.customerPhone || "";
    const smsBannerMarkup = smsMessage
        ? `
            <div class="sms-otp-banner" role="status">
                <div class="sms-otp-banner-header">
                    <span class="sms-otp-badge">📱 SMS Sent</span>
                    ${smsRecipient ? `<span class="sms-otp-recipient">To ${escapeHtml(smsRecipient)}</span>` : ""}
                </div>
                <p class="sms-otp-message">${escapeHtml(smsMessage)}</p>
            </div>
        `
        : "";
    const otpSection = order.otpVerified
        ? `
            <div class="delivery-otp-box is-verified">
                <span class="otp-verified-badge">✓ Delivery OTP Verified</span>
                ${order.customerPhone ? `<span class="delivery-otp-phone">Mobile: ${escapeHtml(order.customerPhone)}</span>` : ""}
            </div>
        `
        : order.deliveryOtp
            ? `
                <div class="delivery-otp-box">
                    <div class="delivery-otp-details">
                        <strong class="delivery-otp-label">Delivery OTP: <span class="delivery-otp-code">${escapeHtml(order.deliveryOtp)}</span></strong>
                        ${order.customerPhone ? `<span class="delivery-otp-phone">Mobile: ${escapeHtml(order.customerPhone)}</span>` : ""}
                    </div>
                    <p class="delivery-otp-hint">Share this 4-digit OTP with your delivery partner at doorstep handover.</p>
                    <a class="rider-otp-link" href="${escapeHtml(verifyUrl)}">Rider OTP Check 🛵</a>
                </div>
            `
            : (order.customerPhone ? `<p class="order-receipt-meta">Mobile: ${escapeHtml(order.customerPhone)}</p>` : "");
    orderReceipt.innerHTML = `
        <div class="order-receipt-header">
            <div>
                <span class="order-receipt-badge">Order confirmed</span>
                <h3>${escapeHtml(order.orderNumber)}</h3>
            </div>
            <strong>${formatPrice(order.totalInr)}</strong>
        </div>
        <p class="order-receipt-meta">⚡ Express delivery in ${etaMin}–${etaMax} mins · −18°C dry-ice packed</p>
        ${addressSummary ? `<p class="order-receipt-meta">Delivering to: ${escapeHtml(addressSummary)}</p>` : ""}
        <p class="order-receipt-meta">Payment: ${escapeHtml(formatPaymentMethodLabel(order.paymentMethod))}</p>
        ${smsBannerMarkup}
        ${otpSection}
        <ul class="order-receipt-items">${itemsMarkup}</ul>
        <div class="order-receipt-total">
            <span>Order total</span>
            <strong>${formatPrice(order.totalInr)}</strong>
        </div>
        <a class="order-receipt-link" href="/orders.html">View &amp; track order →</a>
    `;
    orderReceipt.hidden = false;
}

function getSelectedPaymentMethod(): string {
    const selected = document.querySelector<HTMLInputElement>('input[name="payment-method"]:checked');
    return selected?.value || "upi";
}

function updatePaymentDeskView() {
    if (!paymentDesk) return;
    const subtotal = cart.reduce((sum, item) => item.unitPriceInr * item.quantity + sum, 0);
    const deliveryFee = subtotal >= 499 || subtotal === 0 ? 0 : 39;
    const payable = subtotal + deliveryFee;
    if (paymentDeskAmount) paymentDeskAmount.textContent = formatPrice(payable);
    if (paymentDeskBreakdown) {
        paymentDeskBreakdown.textContent = deliveryFee === 0
            ? `Items ${formatPrice(subtotal)} + FREE Express Delivery`
            : `Items ${formatPrice(subtotal)} + ₹39 Express Delivery (free above ₹499)`;
    }
    const method = getSelectedPaymentMethod();
    if (paymentUpiFields) paymentUpiFields.hidden = method !== "upi";
    if (paymentCardFields) paymentCardFields.hidden = method !== "card";
    if (paymentCodFields) paymentCodFields.hidden = method !== "cod";
    if (paymentUpiInput) paymentUpiInput.required = method === "upi";
    if (paymentCodConfirm) paymentCodConfirm.required = method === "cod";
    clearAllPaymentErrors();
}

function openPaymentDesk() {
    if (!currentUser) {
        closeCart();
        openLogin();
        loginMessage.textContent = "Sign in or create an account to place this order.";
        return;
    }
    if (cart.length === 0 || cartBusy) return;
    hideOrderReceipt();
    syncAddressAndEtaUi(false);
    updatePaymentDeskView();
    if (paymentDesk) {
        paymentDesk.hidden = false;
        paymentDesk.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    checkoutButton.hidden = true;
}

function closePaymentDesk() {
    clearAllPaymentErrors();
    if (paymentDesk) paymentDesk.hidden = true;
    checkoutButton.hidden = false;
}

document.querySelectorAll<HTMLInputElement>('input[name="payment-method"]').forEach((radio) => {
    radio.addEventListener("change", updatePaymentDeskView);
});
paymentBackButton?.addEventListener("click", closePaymentDesk);

paymentPhoneInput?.addEventListener("input", () => {
    setFieldError(paymentPhoneInput, errorPhone, null);
});
paymentPhoneInput?.addEventListener("blur", () => {
    setFieldError(paymentPhoneInput, errorPhone, validatePhone(paymentPhoneInput.value));
});

paymentAddressLineInput?.addEventListener("input", () => {
    setFieldError(paymentAddressLineInput, errorAddress, null);
});
paymentAddressLineInput?.addEventListener("blur", () => {
    setFieldError(paymentAddressLineInput, errorAddress, validateAddressLine(paymentAddressLineInput.value));
});

paymentPincodeInput?.addEventListener("input", () => {
    const digits = paymentPincodeInput.value.replace(/\D/g, "").slice(0, 6);
    if (paymentPincodeInput.value !== digits) {
        paymentPincodeInput.value = digits;
    }
    setFieldError(paymentPincodeInput, errorPincode, null);
});
paymentPincodeInput?.addEventListener("blur", () => {
    setFieldError(paymentPincodeInput, errorPincode, validatePincode(paymentPincodeInput.value));
});

paymentUpiInput?.addEventListener("input", () => {
    setFieldError(paymentUpiInput, errorUpiId, null);
});
paymentUpiInput?.addEventListener("blur", () => {
    if (getSelectedPaymentMethod() === "upi") {
        setFieldError(paymentUpiInput, errorUpiId, validateUpiId(paymentUpiInput.value));
    }
});

paymentCardNumber?.addEventListener("input", () => {
    const raw = paymentCardNumber.value;
    const cursor = paymentCardNumber.selectionStart ?? raw.length;
    const digitsBeforeCursor = raw.slice(0, cursor).replace(/\D/g, "").length;
    const digits = raw.replace(/\D/g, "").slice(0, 19);
    const formatted = digits.replace(/(\d{4})(?=\d)/g, "$1 ");
    if (paymentCardNumber.value !== formatted) {
        paymentCardNumber.value = formatted;
        let newPos = 0;
        let seenDigits = 0;
        while (newPos < formatted.length && seenDigits < digitsBeforeCursor) {
            if (/\d/.test(formatted[newPos])) seenDigits += 1;
            newPos += 1;
        }
        paymentCardNumber.setSelectionRange(newPos, newPos);
    }
    setFieldError(paymentCardNumber, errorCardNumber, null);
});
paymentCardNumber?.addEventListener("blur", () => {
    if (getSelectedPaymentMethod() === "card") {
        setFieldError(paymentCardNumber, errorCardNumber, validateCardNumber(paymentCardNumber.value));
    }
});

paymentCardExpiry?.addEventListener("input", (event) => {
    const inputEvent = event as InputEvent;
    const isDeleting = inputEvent.inputType?.startsWith("delete") ?? false;
    const digits = paymentCardExpiry.value.replace(/\D/g, "").slice(0, 4);
    let formatted = digits;
    if (digits.length > 2) {
        formatted = `${digits.slice(0, 2)}/${digits.slice(2)}`;
    } else if (digits.length === 2 && (!isDeleting || paymentCardExpiry.value.includes("/"))) {
        formatted = `${digits}/`;
    }
    if (paymentCardExpiry.value !== formatted) {
        paymentCardExpiry.value = formatted;
    }
    setFieldError(paymentCardExpiry, errorCardExpiry, null);
});
paymentCardExpiry?.addEventListener("blur", () => {
    if (getSelectedPaymentMethod() === "card") {
        setFieldError(paymentCardExpiry, errorCardExpiry, validateExpiryMMYY(paymentCardExpiry.value));
    }
});

paymentCardCvv?.addEventListener("input", () => {
    const digits = paymentCardCvv.value.replace(/\D/g, "").slice(0, 4);
    if (paymentCardCvv.value !== digits) {
        paymentCardCvv.value = digits;
    }
    setFieldError(paymentCardCvv, errorCardCvv, null);
});
paymentCardCvv?.addEventListener("blur", () => {
    if (getSelectedPaymentMethod() === "card") {
        setFieldError(paymentCardCvv, errorCardCvv, validateCardCvv(paymentCardCvv.value));
    }
});

paymentCodConfirm?.addEventListener("change", () => {
    if (paymentCodConfirm.checked) {
        setFieldError(paymentCodConfirm, errorCodConfirm, null);
    }
});
paymentCodConfirm?.addEventListener("blur", () => {
    if (getSelectedPaymentMethod() === "cod") {
        setFieldError(paymentCodConfirm, errorCodConfirm, validateCodConfirm(paymentCodConfirm.checked));
    }
});

async function clearCart() {
    if (cartBusy || cart.length === 0) return;
    const previousCart = copyCart();
    closePaymentDesk();
    hideOrderReceipt();
    cart.splice(0, cart.length);
    renderCart();
    if (!currentUser) {
        clearGuestCart();
        setCartStatus("Cart cleared.", "success");
        return;
    }
    await commitCartChange(previousCart);
    if (cart.length === 0) {
        setCartStatus("Cart cleared.", "success");
    }
}

async function placeDemoOrder() {
    if (!currentUser) {
        closeCart();
        openLogin();
        loginMessage.textContent = "Sign in or create an account to place this order.";
        return;
    }
    if (cart.length === 0 || cartBusy) return;

    const paymentMethod = getSelectedPaymentMethod();
    if (!validatePaymentFields(paymentMethod)) {
        return;
    }
    const customerPhone = normalizePhone(paymentPhoneInput?.value || "");
    const addressLine = paymentAddressLineInput?.value.trim() || "";
    const area = paymentAreaInput?.value.trim() || "";
    const deliveryPincode = paymentPincodeInput?.value.trim() || "";
    const deliveryAddress = area && !addressLine.toLowerCase().includes(area.toLowerCase())
        ? `${addressLine}, ${area}`
        : addressLine;

    let paymentDetails: {
        upiId?: string;
        cardNumber?: string;
        cardExpiry?: string;
        cardCvv?: string;
        codConfirmed?: boolean;
    };
    if (paymentMethod === "upi") {
        paymentDetails = { upiId: paymentUpiInput?.value.trim() || "" };
    } else if (paymentMethod === "card") {
        paymentDetails = {
            cardNumber: (paymentCardNumber?.value || "").replace(/\s+/g, ""),
            cardExpiry: paymentCardExpiry?.value.trim() || "",
            cardCvv: paymentCardCvv?.value.trim() || ""
        };
    } else {
        paymentDetails = { codConfirmed: Boolean(paymentCodConfirm?.checked) };
    }

    cartBusy = true;
    renderCart();
    const originalSubmitText = paymentSubmitButton?.textContent || "Pay & Place Express Order";
    if (paymentSubmitButton) {
        paymentSubmitButton.disabled = true;
        paymentSubmitButton.textContent = "Confirming order...";
    }
    if (paymentBackButton) paymentBackButton.disabled = true;
    setCartStatus("Processing payment & confirming express order...");
    try {
        const payload = await postJson("/api/orders", {
            paymentMethod,
            paymentDetails,
            customerPhone,
            deliveryAddress,
            deliveryPincode
        });
        const confirmedOrder = payload.order as Order;
        const smsDispatch = payload?.smsDispatch as SmsDispatchInfo | undefined;
        if (currentUser) {
            const serverUser = (payload?.user || {}) as Partial<StoreUser>;
            const orderEta = (
                typeof confirmedOrder.etaMinMinutes === "number"
                && typeof confirmedOrder.etaMaxMinutes === "number"
            )
                ? {
                    minMinutes: confirmedOrder.etaMinMinutes,
                    maxMinutes: confirmedOrder.etaMaxMinutes,
                    zone: serverUser.eta?.zone || currentUser.eta?.zone || estimateEtaForPincode(deliveryPincode).zone
                }
                : undefined;
            currentUser = {
                ...currentUser,
                ...serverUser,
                phone: serverUser.phone || customerPhone,
                addressLine: serverUser.addressLine || addressLine,
                area: serverUser.area ?? (area || currentUser.area || ""),
                pincode: serverUser.pincode || deliveryPincode,
                eta: serverUser.eta || orderEta || estimateEtaForPincode(deliveryPincode)
            };
            syncAddressAndEtaUi(true);
        }
        const activeEta = getCurrentEta();
        const etaMin = typeof confirmedOrder.etaMinMinutes === "number" ? confirmedOrder.etaMinMinutes : activeEta.minMinutes;
        const etaMax = typeof confirmedOrder.etaMaxMinutes === "number" ? confirmedOrder.etaMaxMinutes : activeEta.maxMinutes;
        cart.splice(0, cart.length);
        clearGuestCart();
        if (paymentCardCvv) paymentCardCvv.value = "";
        if (paymentCodConfirm) paymentCodConfirm.checked = false;
        closePaymentDesk();
        renderOrderReceipt(confirmedOrder, smsDispatch);
        renderCart();
        setCartStatus(
            `Order ${confirmedOrder.orderNumber} confirmed via ${formatPaymentMethodLabel(paymentMethod)}! Express rider arriving in ${etaMin}–${etaMax} mins.`,
            "success"
        );
        // Self-update live stock counts across catalog & product page immediately
        await loadCartCatalog();
        if (!isOrdersPage && !isProductPage && !isLoginPage) {
            await loadCatalog();
        } else if (isProductPage) {
            renderProductDetailPage();
        }
        if (currentUser) await loadAccountOrders();
    } catch (error) {
        setCartStatus(`Could not place the order: ${error.message}`, "error");
        console.error("Could not place a FrostBite order:", error);
    } finally {
        cartBusy = false;
        if (paymentSubmitButton) {
            paymentSubmitButton.disabled = false;
            paymentSubmitButton.textContent = originalSubmitText;
        }
        if (paymentBackButton) paymentBackButton.disabled = false;
        renderCart();
    }
}

function navigateToSearch(query, category) {
    const params = new URLSearchParams();
    const trimmedQuery = query.trim();
    if (trimmedQuery) params.set("q", trimmedQuery);
    if (category) params.set("category", category);

    const searchUrl = params.toString()
        ? `/search.html?${params.toString()}`
        : "/search.html";
    window.location.assign(searchUrl);
}

searchForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    navigateToSearch(searchInput?.value || "", categorySelect?.value || "");
});

categorySelect?.addEventListener("change", () => {
    updateCategoryNavigation();
    navigateToSearch(searchInput?.value || "", categorySelect.value);
});

document.querySelectorAll<HTMLElement>("[data-category-nav]").forEach((button) => {
    button.addEventListener("click", () => {
        const query = button.hasAttribute("data-clear-search") ? "" : searchInput.value;
        navigateToSearch(query, button.dataset.categoryNav);
    });
});

document.querySelectorAll<HTMLElement>("[data-collection-search]").forEach((button) => {
    button.addEventListener("click", () => {
        navigateToSearch(button.dataset.collectionSearch, "");
    });
});

const quickFilterButtons = document.querySelectorAll<HTMLButtonElement>("[data-quick-filter]");
quickFilterButtons.forEach((button) => {
    button.addEventListener("click", () => {
        const filter = button.dataset.quickFilter || "all";
        quickFilterButtons.forEach((chip) => {
            const active = chip === button;
            chip.classList.toggle("active", active);
            chip.setAttribute("aria-pressed", String(active));
        });
        if (filter === "all") {
            searchInput.value = "";
            categorySelect.value = "";
        } else if (filter.startsWith("category:")) {
            searchInput.value = "";
            categorySelect.value = filter.slice("category:".length);
        } else if (filter.startsWith("search:")) {
            categorySelect.value = "";
            searchInput.value = filter.slice("search:".length);
        }
        updateCategoryNavigation();
        loadCatalog(false);
    });
});

if (loadMoreButton) {
    loadMoreButton.addEventListener("click", () => {
        loadCatalog(true);
    });
}

function openMenu() {
    menuTrigger = (document.activeElement as HTMLElement | null);
    navigationOverlay.classList.add("open");
    navigationOverlay.setAttribute("aria-hidden", "false");
    openMenuButton.setAttribute("aria-expanded", "true");
    document.body.classList.add("modal-open");
    closeMenuButton.focus();
}

function closeMenu() {
    if (!navigationOverlay || !navigationOverlay.classList.contains("open")) return;

    navigationOverlay.classList.remove("open");
    navigationOverlay.setAttribute("aria-hidden", "true");
    openMenuButton?.setAttribute("aria-expanded", "false");
    document.body.classList.remove("modal-open");
    if (menuTrigger instanceof HTMLElement) menuTrigger.focus();
}

openMenuButton?.addEventListener("click", openMenu);
closeMenuButton?.addEventListener("click", closeMenu);
navigationOverlay?.addEventListener("click", (event) => {
    if (event.target === navigationOverlay) closeMenu();
});
navigationOverlay?.addEventListener("click", (event) => {
    const button = (event.target as Element).closest<HTMLElement>("[data-drawer-category]");
    if (!button) return;

    navigateToSearch(searchInput?.value || "", button.dataset.drawerCategory);
});
document.querySelectorAll(".navigation-drawer a").forEach((link) => {
    link.addEventListener("click", closeMenu);
});
document.querySelector("#drawer-login")?.addEventListener("click", () => {
    closeMenu();
    openLogin();
});

function addProductToCart(product, variant) {
    if (cartBusy) return;
    if (!product || !variant) {
        setCartStatus("Could not verify this flavour. Please refresh and try again.", "error");
        openCart();
        return;
    }
    if (variant.stock_qty <= 0) {
        setCartStatus(`${product.name} is currently out of stock.`, "error");
        openCart();
        return;
    }

    hideOrderReceipt();
    const previousCart = copyCart();
    const existing = cart.find((item) => item.variantId === variant.variant_id);
    const maxQty = Math.min(20, variant.stock_qty);

    if (existing) {
        existing.stockQty = variant.stock_qty;
        if (existing.quantity >= maxQty) {
            const limitMessage = existing.quantity >= 20 && variant.stock_qty > 20
                ? `You can order up to 20 units of ${product.name} per order.`
                : `Only ${maxQty} of ${product.name} are available.`;
            setCartStatus(limitMessage, "error");
            openCart();
            return;
        }
        existing.quantity += 1;
    } else {
        cart.push({
            variantId: variant.variant_id,
            productId: product.product_id,
            name: product.name,
            sizeLabel: variant.size_label,
            quantityMl: variant.quantity_ml,
            unitPriceInr: variant.price_inr,
            quantity: 1,
            stockQty: variant.stock_qty
        });
    }

    renderCart();
    void commitCartChange(previousCart);
    openCart();
}

/** Normalize recommendation payloads across supported /api/ai/recommend response shapes. */
function resolveAiRecommendations(payload: any): { reply: string; items: AiRecommendationItem[] } {
    const replyCandidates = [
        payload?.reply,
        payload?.message,
        payload?.answer,
        payload?.summary,
        payload?.explanation
    ];
    const reply = replyCandidates.find((entry) => typeof entry === "string" && entry.trim().length > 0)?.trim() || "";

    const rawList: any[] = Array.isArray(payload?.recommendations)
        ? payload.recommendations
        : Array.isArray(payload?.products)
            ? payload.products
            : Array.isArray(payload?.items)
                ? payload.items
                : Array.isArray(payload?.matches)
                    ? payload.matches
                    : Array.isArray(payload?.results)
                        ? payload.results
                        : Array.isArray(payload?.product_ids)
                            ? payload.product_ids.map((id: unknown) => ({ product_id: id }))
                            : [];

    const items: AiRecommendationItem[] = [];
    const seenProductIds = new Set<string>();

    for (const entry of rawList) {
        if (items.length >= 4) break;
        const entryObj = typeof entry === "string" ? { product_id: entry } : entry;
        if (!entryObj || typeof entryObj !== "object") continue;

        const nestedProduct = entryObj.product && typeof entryObj.product === "object" ? entryObj.product : entryObj;
        const productId = typeof nestedProduct.product_id === "string"
            ? nestedProduct.product_id
            : typeof entryObj.product_id === "string"
                ? entryObj.product_id
                : typeof nestedProduct.id === "string"
                    ? nestedProduct.id
                    : typeof entryObj.id === "string"
                        ? entryObj.id
                        : "";

        if (!productId || seenProductIds.has(productId)) continue;

        const catalogMatch = cartCatalog.find((p) => p.product_id === productId);
        let fallbackProduct: Product | undefined;
        if (Array.isArray(nestedProduct.variants) && nestedProduct.variants.length > 0) {
            fallbackProduct = nestedProduct as Product;
        } else if (typeof nestedProduct.variant_id === "string" && typeof nestedProduct.price_inr === "number") {
            fallbackProduct = {
                ...(nestedProduct as Product),
                product_id: productId,
                variants: [{
                    variant_id: nestedProduct.variant_id,
                    product_id: productId,
                    sku: typeof nestedProduct.sku === "string" ? nestedProduct.sku : "",
                    size_label: typeof nestedProduct.size_label === "string" ? nestedProduct.size_label : "Regular tub",
                    quantity_ml: typeof nestedProduct.quantity_ml === "number" ? nestedProduct.quantity_ml : 250,
                    price_inr: nestedProduct.price_inr,
                    stock_qty: typeof nestedProduct.stock_qty === "number" ? nestedProduct.stock_qty : 10
                }]
            };
        }
        const product = catalogMatch || fallbackProduct;
        if (!product || !Array.isArray(product.variants) || product.variants.length === 0) continue;

        const preferredVariantId = typeof entryObj.variant_id === "string"
            ? entryObj.variant_id
            : typeof entryObj.recommended_variant_id === "string"
                ? entryObj.recommended_variant_id
                : typeof nestedProduct.variant_id === "string"
                    ? nestedProduct.variant_id
                    : "";
        const variant = (preferredVariantId && product.variants.find((v) => v.variant_id === preferredVariantId))
            || getSelectedVariant(product);
        if (!variant) continue;

        const reasonCandidate = [entryObj.reason, entryObj.match_reason, entryObj.why, entryObj.note, entryObj.highlight]
            .find((val) => typeof val === "string" && val.trim().length > 0);

        seenProductIds.add(productId);
        items.push({
            product,
            variant,
            reason: typeof reasonCandidate === "string" ? reasonCandidate.trim() : undefined
        });
    }

    return { reply, items };
}

function renderAiRecommendationCard(entry: AiRecommendationItem): string {
    const { product, variant, reason } = entry;
    const productImage = PRODUCT_IMAGES[product.product_id];
    const image = productImage || getRepresentativeImage(product.product_id);
    const artStyle = productImage ? productImage.style : "representative";
    const imageAlt = productImage
        ? image.alt
        : `${product.name} ice cream`;
    const productUrl = getProductDetailUrl(product);
    const categoryLabel = CATEGORY_LABELS[product.category_id] || "Ice cream";
    const subtitle = reason || product.flavor_profile || product.description;

    return `
        <article class="ai-rec-card" data-product-id="${escapeHtml(product.product_id)}">
            <a class="ai-rec-thumb ${artStyle}" href="${productUrl}" aria-label="View ${escapeHtml(product.name)}">
                <img src="${image.src}" alt="${escapeHtml(imageAlt)}" loading="lazy" decoding="async">
            </a>
            <div class="ai-rec-body">
                <div class="ai-rec-meta">
                    <span class="ai-rec-category">${escapeHtml(categoryLabel.toUpperCase())}</span>
                    <strong class="ai-rec-price">${formatPrice(variant.price_inr)}</strong>
                </div>
                <h3 class="ai-rec-title"><a href="${productUrl}">${escapeHtml(product.name)}</a></h3>
                <p class="ai-rec-reason">${escapeHtml(subtitle)}</p>
                <p class="ai-rec-size">${escapeHtml(variant.size_label)} · ${variant.quantity_ml} ml</p>
                <div class="ai-rec-actions">
                    <button class="add-button ai-rec-add" type="button"
                        data-ai-add-product="${escapeHtml(product.product_id)}"
                        data-variant-id="${escapeHtml(variant.variant_id)}"
                        ${variant.stock_qty <= 0 ? "disabled" : ""}>
                        ${variant.stock_qty > 0 ? 'Add <span>+</span>' : "Sold out"}
                    </button>
                    <a class="ai-rec-view" href="${productUrl}">View</a>
                </div>
            </div>
        </article>
    `;
}

function updateActiveAiPromptPill(activeQuery: string) {
    const normalized = activeQuery.trim().toLowerCase();
    aiPromptButtons.forEach((button) => {
        const promptValue = (button.dataset.aiPrompt || "").trim().toLowerCase();
        const isActive = Boolean(normalized && promptValue === normalized);
        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", String(isActive));
    });
}

function formatInlineRichText(escapedLine: string): string {
    return escapedLine.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

/** Safely format Frosty AI replies, including multiline or inline numbered step-by-step guides. */
function formatBotMessageHtml(rawText: string): string {
    let text = rawText.replace(/\r\n?/g, "\n").trim();
    if (!text) return "<p>How can I help you scoop today?</p>";

    if (!text.includes("\n") && /(?:^|\s)1[\.\)]\s+.+\s+2[\.\)]\s+/.test(text)) {
        text = text.replace(/\s+(?=\d+[\.\)]\s+)/g, "\n");
    }

    const lines = text.split("\n");
    const blocks: string[] = [];
    let listType: "ol" | "ul" | null = null;
    let listItems: string[] = [];

    const flushList = () => {
        if (!listType || listItems.length === 0) return;
        const cls = listType === "ol" ? "ai-guide-steps" : "ai-guide-list";
        blocks.push(`<${listType} class="${cls}">${listItems.map((item) => `<li>${item}</li>`).join("")}</${listType}>`);
        listType = null;
        listItems = [];
    };

    for (const rawLine of lines) {
        const line = rawLine.trim();
        if (!line) {
            flushList();
            continue;
        }
        const olMatch = line.match(/^\d+[\.\)]\s+(.+)$/);
        if (olMatch) {
            if (listType !== "ol") flushList();
            listType = "ol";
            listItems.push(formatInlineRichText(escapeHtml(olMatch[1])));
            continue;
        }
        const ulMatch = line.match(/^[-*•]\s+(.+)$/);
        if (ulMatch) {
            if (listType !== "ul") flushList();
            listType = "ul";
            listItems.push(formatInlineRichText(escapeHtml(ulMatch[1])));
            continue;
        }
        flushList();
        const headingMatch = line.match(/^#{1,4}\s+(.+)$/);
        if (headingMatch) {
            blocks.push(`<p class="ai-guide-title"><strong>${formatInlineRichText(escapeHtml(headingMatch[1]))}</strong></p>`);
        } else {
            blocks.push(`<p>${formatInlineRichText(escapeHtml(line))}</p>`);
        }
    }
    flushList();
    return blocks.join("");
}

function scrollAiChatToBottom() {
    if (!aiChatLog) return;
    aiChatLog.scrollTop = aiChatLog.scrollHeight;
}

function appendAiUserBubble(query: string) {
    if (!aiChatLog) return;
    const turn = document.createElement("div");
    turn.className = "ai-chat-turn ai-chat-turn-user";
    turn.innerHTML = `<div class="ai-bubble ai-bubble-user">${escapeHtml(query)}</div>`;
    aiChatLog.append(turn);
    scrollAiChatToBottom();
}

function appendAiBotPlaceholder(): HTMLElement | null {
    if (!aiChatLog) return null;
    const turn = document.createElement("div");
    turn.className = "ai-chat-turn ai-chat-turn-bot is-thinking";
    turn.innerHTML = `
        <img class="ai-chat-avatar" src="assets/avatars/thinking.webp" alt="" width="32" height="32" decoding="async">
        <div class="ai-bubble ai-bubble-bot">
            <p class="ai-typing-dots">Frosty is checking flavour chunks &amp; store guides...</p>
        </div>
    `;
    aiChatLog.append(turn);
    scrollAiChatToBottom();
    return turn;
}

function updateAiBotTurn(
    turnEl: HTMLElement | null,
    htmlContent: string,
    options: { isError?: boolean; avatarSrc?: string } = {}
) {
    if (!turnEl) return;
    turnEl.classList.remove("is-thinking");
    const avatar = turnEl.querySelector<HTMLImageElement>(".ai-chat-avatar");
    if (avatar && options.avatarSrc) {
        avatar.src = options.avatarSrc;
    }
    const bubble = turnEl.querySelector<HTMLElement>(".ai-bubble-bot");
    if (bubble) {
        bubble.classList.toggle("is-error", Boolean(options.isError));
        bubble.innerHTML = htmlContent;
    }
    scrollAiChatToBottom();
}

function renderAiFollowUpPills(rawFollowUps: unknown) {
    if (!aiFollowupPills) return;
    const list = Array.isArray(rawFollowUps) ? rawFollowUps : [];
    const normalized = list
        .map((entry) => {
            if (typeof entry === "string") {
                const text = entry.trim();
                return text ? { label: text, query: text } : null;
            }
            if (entry && typeof entry === "object") {
                const obj = entry as Record<string, unknown>;
                const label = typeof obj.label === "string" ? obj.label.trim()
                    : typeof obj.text === "string" ? obj.text.trim()
                    : typeof obj.prompt === "string" ? obj.prompt.trim()
                    : "";
                const query = typeof obj.query === "string" ? obj.query.trim()
                    : typeof obj.prompt === "string" ? obj.prompt.trim()
                    : label;
                return label && query ? { label, query } : null;
            }
            return null;
        })
        .filter((item): item is { label: string; query: string } => Boolean(item))
        .slice(0, 6);

    if (normalized.length === 0) {
        aiFollowupPills.replaceChildren();
        aiFollowupPills.hidden = true;
        return;
    }

    aiFollowupPills.innerHTML = normalized.map((item) => `
        <button class="ai-followup-pill" type="button" data-ai-followup="${escapeHtml(item.query)}">
            ${escapeHtml(item.label)}
        </button>
    `).join("");
    aiFollowupPills.hidden = false;
}

async function runAiRecommendation(rawQuery: string) {
    if (!aiConciergeForm || !aiQueryInput || !aiConciergeResults || !aiConciergeReply || !aiConciergeGrid) return;

    const query = rawQuery.trim();
    if (!query) {
        aiConciergeReply.classList.remove("is-error");
        aiConciergeReply.textContent = "Tell Frosty what flavours, cravings, budget, or allergies to look for!";
        aiQueryInput.focus();
        return;
    }

    updateActiveAiPromptPill(query);
    aiQueryInput.value = "";
    if (aiRecommendRequest) aiRecommendRequest.abort();
    aiRecommendRequest = new AbortController();
    const requestVersion = ++aiRecommendRequestVersion;

    appendAiUserBubble(query);
    const pendingBotTurn = appendAiBotPlaceholder();
    renderAiFollowUpPills([]);

    aiConciergeCard?.classList.add("is-loading");
    if (aiConciergeAvatar) aiConciergeAvatar.src = "assets/avatars/thinking.webp";
    if (aiConciergeSubmit) {
        aiConciergeSubmit.disabled = true;
        aiConciergeSubmit.textContent = "Thinking...";
    }
    aiConciergeResults.hidden = true;
    aiConciergeReply.classList.remove("is-error");
    aiConciergeReply.textContent = "Frosty is searching flavour chunks for your ideal scoop...";
    aiConciergeGrid.innerHTML = "";

    try {
        const catalogReadyPromise = cartCatalog.length === 0
            ? loadCartCatalog().catch(() => undefined)
            : Promise.resolve();
        const [payload] = await Promise.all([
            apiRequest("/api/ai/recommend", {
                method: "POST",
                headers: { "content-type": "application/json" },
                body: JSON.stringify({ query }),
                signal: aiRecommendRequest.signal
            }),
            catalogReadyPromise
        ]);

        if (requestVersion !== aiRecommendRequestVersion) return;

        const { reply, items } = resolveAiRecommendations(payload);
        aiRecommendedItems = items;
        aiConciergeCard?.classList.remove("is-loading");
        const replyAvatar = items.length > 0 ? "assets/avatars/celebrate.webp" : "assets/avatars/wave.webp";
        if (aiConciergeAvatar) aiConciergeAvatar.src = replyAvatar;

        const resolvedReply = reply || (
            items.length > 0
                ? "Here are Frosty's top scoop picks for you!"
                : "Frosty checked the creamery, but couldn't find an exact match. Try another flavour, budget, or dietary note!"
        );

        const extraSteps = Array.isArray(payload?.steps)
            ? payload.steps.filter((step: unknown): step is string => typeof step === "string" && step.trim().length > 0)
            : [];
        let botHtml = formatBotMessageHtml(resolvedReply);
        if (extraSteps.length > 0 && !resolvedReply.includes(extraSteps[0].trim())) {
            botHtml += `<ol class="ai-guide-steps">${extraSteps.map((step) => `<li>${formatInlineRichText(escapeHtml(step.trim()))}</li>`).join("")}</ol>`;
        }

        updateAiBotTurn(pendingBotTurn, botHtml, { avatarSrc: replyAvatar });
        aiConciergeReply.classList.remove("is-error");
        aiConciergeReply.textContent = resolvedReply;

        renderAiFollowUpPills(payload?.followUps);

        if (items.length > 0) {
            aiConciergeGrid.innerHTML = items.map(renderAiRecommendationCard).join("");
            aiConciergeResults.hidden = false;
        } else {
            aiConciergeGrid.innerHTML = "";
            aiConciergeResults.hidden = true;
        }
    } catch (error) {
        if (error?.name === "AbortError") {
            pendingBotTurn?.remove();
            return;
        }
        if (requestVersion !== aiRecommendRequestVersion) return;

        aiRecommendedItems = [];
        aiConciergeCard?.classList.remove("is-loading");
        if (aiConciergeAvatar) aiConciergeAvatar.src = "assets/avatars/thinking.webp";
        const errorText = `Frosty couldn't reach the AI scoop concierge: ${error.message}`;
        updateAiBotTurn(pendingBotTurn, `<p>${escapeHtml(errorText)}</p>`, {
            isError: true,
            avatarSrc: "assets/avatars/oops.webp"
        });
        aiConciergeReply.classList.add("is-error");
        aiConciergeReply.textContent = errorText;
        aiConciergeGrid.innerHTML = "";
        aiConciergeResults.hidden = true;
        console.error("Could not load Frosty AI recommendations:", error);
    } finally {
        if (requestVersion === aiRecommendRequestVersion) {
            aiConciergeCard?.classList.remove("is-loading");
            if (aiConciergeSubmit) {
                aiConciergeSubmit.disabled = false;
                aiConciergeSubmit.textContent = "Ask Frosty";
            }
        }
    }
}

if (aiConciergeForm && aiQueryInput && aiConciergeResults) {
    aiQueryInput.addEventListener("input", () => {
        updateActiveAiPromptPill(aiQueryInput.value);
    });

    aiConciergeForm.addEventListener("submit", (event) => {
        event.preventDefault();
        void runAiRecommendation(aiQueryInput.value);
    });

    aiPromptButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const prompt = (button.dataset.aiPrompt || button.textContent || "").trim();
            void runAiRecommendation(prompt);
        });
    });

    aiFollowupPills?.addEventListener("click", (event) => {
        const chip = (event.target as Element).closest<HTMLButtonElement>("[data-ai-followup]");
        if (!chip) return;
        const prompt = (chip.dataset.aiFollowup || chip.textContent || "").trim();
        if (!prompt) return;
        void runAiRecommendation(prompt);
    });

    aiConciergeResults.addEventListener("click", (event) => {
        const addBtn = (event.target as Element).closest<HTMLButtonElement>("[data-ai-add-product]");
        if (!addBtn || addBtn.disabled || cartBusy) return;

        const productId = addBtn.dataset.aiAddProduct;
        const variantId = addBtn.dataset.variantId;
        if (!productId) return;

        const product = cartCatalog.find((item) => item.product_id === productId)
            || aiRecommendedItems.find((item) => item.product.product_id === productId)?.product;
        const variant = product?.variants.find((item) => item.variant_id === variantId)
            || (product ? getSelectedVariant(product) : undefined);

        addProductToCart(product, variant);
    });
}

if (productGrid) {
    productGrid.addEventListener("change", (event) => {
        if (!(event.target as Element).matches(".variant-select")) return;

        const card = (event.target as Element).closest<HTMLElement>(".product-card");
        const product = products.find((item) => item.product_id === card.dataset.productId);
        const variant = product.variants.find((item) => item.variant_id === (event.target as HTMLSelectElement).value);
        const addButton = card.querySelector<HTMLButtonElement>(".add-button");

        card.querySelector(".product-price").textContent = formatPrice(variant.price_inr);
        card.querySelector(".stock-status").textContent = variant.stock_qty > 0
            ? "In stock"
            : "Out of stock";
        addButton.dataset.variantId = variant.variant_id;
        addButton.dataset.price = String(variant.price_inr);
        addButton.disabled = variant.stock_qty <= 0;
        addButton.innerHTML = variant.stock_qty > 0 ? 'Add <span>+</span>' : "Sold out";
    });

    productGrid.addEventListener("click", (event) => {
        const resetButton = (event.target as Element).closest<HTMLButtonElement>("[data-reset-search]");
        if (resetButton) {
            searchInput.value = "";
            categorySelect.value = "";
            quickFilterButtons.forEach((chip) => {
                const isAll = chip.dataset.quickFilter === "all";
                chip.classList.toggle("active", isAll);
                chip.setAttribute("aria-pressed", String(isAll));
            });
            updateCategoryNavigation();
            if (isSearchPage) {
                navigateToSearch("", "");
                return;
            }
            void loadCatalog(false);
            return;
        }

        const button = (event.target as Element).closest<HTMLButtonElement>(".add-button");
        if (!button || button.disabled || cartBusy) return;

        const product = products.find((item) => item.product_id === button.dataset.productId);
        const variant = product?.variants.find((item) => item.variant_id === button.dataset.variantId);
        addProductToCart(product, variant);
    });
}

if (productDetailPage) {
    const variantSelect = document.querySelector<HTMLSelectElement>("#product-detail-variant");
    const addButton = document.querySelector<HTMLButtonElement>("#product-detail-add");

    variantSelect.addEventListener("change", () => {
        const item = cartVariantsById.get(variantSelect.value);
        if (!item || item.product.product_id !== pageParams.get("id")) {
            document.querySelector("#product-detail-stock").textContent = "Unavailable; refresh to retry.";
            addButton.disabled = true;
            setCartStatus("Could not update this flavour. Please refresh and try again.", "error");
            return;
        }

        document.querySelector("#product-detail-price").textContent = formatPrice(item.variant.price_inr);
        document.querySelector("#product-detail-stock").textContent = item.variant.stock_qty > 0
            ? "In stock"
            : "Out of stock";
        addButton.dataset.variantId = item.variant.variant_id;
        addButton.disabled = item.variant.stock_qty <= 0;
        addButton.textContent = item.variant.stock_qty > 0 ? "Add to cart" : "Sold out";
    });

    productDetailPage.addEventListener("click", (event) => {
        const button = (event.target as Element).closest<HTMLButtonElement>("#product-detail-add");
        if (!button || button.disabled || cartBusy) return;

        const item = cartVariantsById.get(button.dataset.variantId);
        if (!item || item.product.product_id !== button.dataset.productId) {
            setCartStatus("Could not verify this flavour. Please refresh and try again.", "error");
            openCart();
            return;
        }
        addProductToCart(item.product, item.variant);
    });
}

cartItems?.addEventListener("click", (event) => {
    const button = (event.target as Element).closest<HTMLElement>("[data-cart-action]");
    if (!button || cartBusy) return;

    const row = button.closest<HTMLElement>(".cart-row");
    const itemIndex = cart.findIndex((item) => item.variantId === row.dataset.variantId);
    if (itemIndex < 0) return;

    const previousCart = copyCart();
    const action = button.dataset.cartAction;
    if (action === "remove") {
        cart.splice(itemIndex, 1);
    } else if (action === "increase") {
        const maxQty = Math.min(20, cart[itemIndex].stockQty);
        if (cart[itemIndex].quantity >= maxQty) {
            const limitMessage = cart[itemIndex].quantity >= 20 && cart[itemIndex].stockQty > 20
                ? `You can order up to 20 units of ${cart[itemIndex].name} per order.`
                : `Only ${maxQty} of ${cart[itemIndex].name} are available.`;
            setCartStatus(limitMessage, "error");
            return;
        }
        cart[itemIndex].quantity += 1;
    } else if (action === "decrease") {
        cart[itemIndex].quantity = Math.max(1, cart[itemIndex].quantity - 1);
    } else {
        return;
    }

    renderCart();
    void commitCartChange(previousCart);
});

document.querySelector(".cart-button")?.addEventListener("click", openCart);
document.querySelectorAll(".view-cart").forEach((button) => {
    button.addEventListener("click", openCart);
});
document.querySelector(".close-cart")?.addEventListener("click", closeCart);
clearCartButton?.addEventListener("click", () => {
    void clearCart();
});
checkoutButton?.addEventListener("click", openPaymentDesk);
paymentSubmitButton?.addEventListener("click", placeDemoOrder);
document.querySelector<HTMLButtonElement>("#open-address")?.addEventListener("click", () => {
    syncAddressAndEtaUi(true);
    setAddressSaveStatus("", "");
    [addressNameInput, addressLineInput, addressAreaInput, addressPincodeInput, addressPhoneInput].forEach((input) => {
        input?.removeAttribute("aria-invalid");
    });
    addressDialog?.showModal();
});
document.querySelector<HTMLButtonElement>("#close-address")?.addEventListener("click", () => addressDialog?.close());

addressDialog?.addEventListener("click", (event) => {
    if (event.target === addressDialog) addressDialog.close();
});

addressPincodeInput?.addEventListener("input", () => {
    const digits = addressPincodeInput.value.replace(/\D/g, "").slice(0, 6);
    if (addressPincodeInput.value !== digits) {
        addressPincodeInput.value = digits;
    }
    addressPincodeInput.removeAttribute("aria-invalid");
    setAddressSaveStatus("", "");
    updateAddressEtaPreview(digits);
});

addressAreaInput?.addEventListener("input", () => {
    updateAddressEtaPreview(addressPincodeInput?.value || "");
});

[addressNameInput, addressLineInput, addressPhoneInput].forEach((input) => {
    input?.addEventListener("input", () => {
        input.removeAttribute("aria-invalid");
        setAddressSaveStatus("", "");
    });
});

addressForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentUser) {
        setAddressSaveStatus("Sign in to save your delivery address and update your ETA.", "error");
        return;
    }

    const name = addressNameInput?.value.trim() || "";
    const addressLine = addressLineInput?.value.trim() || "";
    const area = addressAreaInput?.value.trim() || "";
    const pincode = addressPincodeInput?.value.trim() || "";
    const phoneRaw = addressPhoneInput?.value.trim() || "";

    const markInvalid = (input: HTMLInputElement | null, message: string) => {
        input?.setAttribute("aria-invalid", "true");
        input?.focus();
        setAddressSaveStatus(message, "error");
    };

    if (!name || name.length > 80) {
        markInvalid(addressNameInput, "Enter recipient name (1 to 80 characters).");
        return;
    }
    const addrErr = validateAddressLine(addressLine);
    if (addrErr) {
        markInvalid(addressLineInput, addrErr);
        return;
    }
    const pinErr = validatePincode(pincode);
    if (pinErr) {
        markInvalid(addressPincodeInput, pinErr);
        return;
    }
    const phoneErr = validatePhone(phoneRaw);
    if (phoneErr) {
        markInvalid(addressPhoneInput, phoneErr);
        return;
    }

    const normalizedPhone = normalizePhone(phoneRaw);
    const originalBtnText = addressSaveButton?.textContent || "Save Address & Update ETA";
    if (addressSaveButton) {
        addressSaveButton.disabled = true;
        addressSaveButton.textContent = "Saving...";
    }
    setAddressSaveStatus("Saving address & updating express ETA...", "");

    try {
        const payload = await postJson("/api/profile", {
            name,
            phone: normalizedPhone,
            addressLine,
            area,
            pincode
        });
        const updatedUser = (payload?.user || {}) as Partial<StoreUser>;
        const resolvedEta = updatedUser.eta || estimateEtaForPincode(pincode);
        currentUser = {
            ...currentUser,
            ...updatedUser,
            name: updatedUser.name || name,
            phone: updatedUser.phone || normalizedPhone,
            addressLine: updatedUser.addressLine || addressLine,
            area: updatedUser.area ?? area,
            pincode: updatedUser.pincode || pincode,
            eta: resolvedEta
        };
        syncAddressAndEtaUi(true);
        updateAccountPanel();
        renderCart();
        const zoneLabel = currentUser.area?.trim() || resolvedEta.zone || "Mumbai";
        setAddressSaveStatus(
            `Saved! Express delivery in ${resolvedEta.minMinutes}–${resolvedEta.maxMinutes} mins to ${zoneLabel} · ${currentUser.pincode}.`,
            "success"
        );
    } catch (error) {
        setAddressSaveStatus(`Could not save address: ${error.message}`, "error");
        console.error("Could not save delivery address:", error);
    } finally {
        if (addressSaveButton) {
            addressSaveButton.disabled = false;
            addressSaveButton.textContent = originalBtnText;
        }
    }
});

cartOverlay?.addEventListener("click", (event) => {
    if (event.target === cartOverlay) closeCart();
});

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        closeCart();
        closeMenu();
        closeLogin();
    }
});

function openLogin() {
    if (isLoginPage) {
        loginEmail?.focus();
        return;
    }
    loginTrigger = (document.activeElement as HTMLElement | null);
    closeCart();
    if (!currentUser) setAuthMode("login");
    loginOverlay.classList.add("open");
    loginOverlay.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    loginMessage.textContent = "";
    if (currentUser && !currentUser.name) accountNameInput.focus();
    else if (currentUser) logoutButton.focus();
    else loginEmail.focus();
}

function closeLogin() {
    if (!loginOverlay || !loginOverlay.classList.contains("open")) return;

    loginOverlay.classList.remove("open");
    loginOverlay.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
    if (loginTrigger instanceof HTMLElement) loginTrigger.focus();
}

const USERNAME_PATTERN = /^[A-Za-z0-9._-]{3,30}$/;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function resolveAvatarId(avatarId?: string | null): string {
    return avatarId && VALID_AVATAR_IDS.has(avatarId) ? avatarId : "wave";
}

function setLoginMood(mood: string, message?: string) {
    if (!loginMoodSticker || !loginMoodAvatar || !loginMoodText) return;
    const safeMood = resolveAvatarId(mood);
    loginMoodSticker.dataset.mood = safeMood;
    loginMoodAvatar.src = `assets/avatars/${safeMood}.webp`;
    loginMoodText.textContent = message || LOGIN_MOOD_COPY[safeMood] || LOGIN_MOOD_COPY.wave;
}

function setAuthMode(mode) {
    authMode = mode;
    document.querySelectorAll<HTMLButtonElement>("[data-auth-mode]").forEach((button) => {
        const active = button.dataset.authMode === mode;
        button.classList.toggle("active", active);
        button.setAttribute("aria-pressed", String(active));
    });

    const registering = mode === "register";
    loginNameField.hidden = !registering;
    loginName.required = registering;
    if (!registering) loginName.removeAttribute("aria-invalid");
    if (loginUsernameField && loginUsername) {
        loginUsernameField.hidden = !registering;
        loginUsername.required = registering;
        if (!registering) loginUsername.removeAttribute("aria-invalid");
    }
    if (loginEmailLabel) {
        loginEmailLabel.textContent = registering ? "Email address" : "Email or username";
    }
    if (loginEmail) {
        loginEmail.type = registering ? "email" : "text";
        loginEmail.autocomplete = registering ? "email" : "username";
        loginEmail.placeholder = registering ? "you@example.com" : "you@example.com or scoop_lover";
        loginEmail.removeAttribute("aria-invalid");
    }
    document.querySelector("#login-title").textContent = registering ? "Create account" : "Sign in";
    if (registering) {
        loginSubtitle.textContent = authProvider === "firebase"
            ? "Add your name, username, and email to create a Firebase account and save your cart and orders."
            : "Add your name, username, and email to create an account and save your cart and orders.";
    } else {
        loginSubtitle.textContent = "Sign in with your email or username to sync your cart and view your orders.";
    }
    passwordHint.textContent = registering
        ? "Use at least 8 characters. Do not reuse a real password."
        : authProvider === "firebase" ? "Use your Firebase account password." : "Use your account password.";
    loginPassword.autocomplete = registering ? "new-password" : "current-password";
    loginSubmit.textContent = registering ? "Create account" : "Sign in";
    loginMessage.textContent = "";
    if (isLoginPage) {
        if (pageParams.get("google_setup") === "1") {
            loginMessage.textContent = "Google Sign-In is ready once GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are added to .env. You can sign in with email or username below.";
        } else if (pageParams.get("google_error")) {
            loginMessage.textContent = "Google sign-in could not be completed. Please try again or sign in with email or username.";
        }
    }
    if (!currentUser) {
        if (isLoginPage && pageParams.get("google_error")) {
            setLoginMood("oops", "Google sign-in hit a bump — try again!");
        } else {
            setLoginMood(
                "wave",
                registering
                    ? "New scoop lover? Let's get you started!"
                    : LOGIN_MOOD_COPY.wave
            );
        }
    }
    loginPassword.removeAttribute("aria-invalid");
    accountNameMessage.textContent = "";
}

function updateAccountPanel() {
    const signedIn = Boolean(currentUser);
    const activeAvatarId = resolveAvatarId(currentUser?.avatarId);
    const activeAvatar = FROSTY_AVATARS.find((avatar) => avatar.id === activeAvatarId) || FROSTY_AVATARS[0];
    const avatarMarkup = `<img class="nav-user-avatar" src="assets/avatars/${activeAvatarId}.webp" alt="">`;

    accountPanel.hidden = !signedIn;
    authFormPanel.hidden = signedIn;
    accountEmail.textContent = signedIn ? currentUser.email : "";
    if (accountUsername) {
        const hasUsername = signedIn && Boolean(currentUser?.username);
        accountUsername.textContent = hasUsername ? `@${currentUser.username}` : "";
        accountUsername.hidden = !hasUsername;
    }
    accountGreeting.textContent = signedIn && currentUser.name
        ? `Hello, ${currentUser.name}!`
        : "";
    accountNameForm.hidden = !signedIn || Boolean(currentUser.name);

    if (avatarPicker) {
        avatarPicker.innerHTML = signedIn
            ? FROSTY_AVATARS.map((avatar) => {
                const isActive = avatar.id === activeAvatarId;
                return `
                    <button
                        type="button"
                        class="avatar-option${isActive ? " active" : ""}"
                        data-avatar-id="${avatar.id}"
                        aria-pressed="${isActive}"
                    >
                        <img src="assets/avatars/${avatar.id}.webp" alt="" width="44" height="44" loading="lazy" decoding="async">
                        <span>${escapeHtml(avatar.label)}</span>
                    </button>
                `;
            }).join("")
            : "";
    }

    if (openLoginIcon) {
        if (signedIn) {
            openLoginIcon.innerHTML = avatarMarkup;
        } else {
            openLoginIcon.textContent = "♙";
        }
    }
    if (drawerAvatar) {
        if (signedIn) {
            drawerAvatar.innerHTML = avatarMarkup;
        } else {
            drawerAvatar.textContent = "♙";
        }
    }
    if (signedIn) {
        setLoginMood(activeAvatarId, `Frosty alias: ${activeAvatar.label}`);
    }

    document.querySelector("#drawer-title").textContent = signedIn && currentUser.name
        ? `Hello, ${currentUser.name}!`
        : "Hello, welcome to FrostBite";
    document.querySelector("#drawer-login").innerHTML = signedIn
        ? 'Your account <span aria-hidden="true">›</span>'
        : 'Sign in to your account <span aria-hidden="true">›</span>';
    document.querySelector("#open-login-label").textContent = signedIn ? "Account" : "Login";
    openLoginButton.setAttribute("aria-label", signedIn ? "Open account" : "Open login");
    document.querySelector("#login-title").textContent = signedIn ? "Your account" : "Sign in";
    loginSubtitle.textContent = signedIn
        ? "Your account, saved cart, and order history."
        : "Sign in with your email or username to sync your cart and view your orders.";
    if (!signedIn) renderOrders([]);
}

function clearGuestCart() {
    try {
        localStorage.removeItem(GUEST_CART_STORAGE_KEY);
        return true;
    } catch (error) {
        console.error("Could not clear the FrostBite guest cart:", error);
        return false;
    }
}

async function restoreAccountCart() {
    const guestItems = serializeCart();
    const payload = guestItems.length
        ? await postJson("/api/cart/merge", { items: guestItems })
        : await apiRequest("/api/cart");

    if (guestItems.length && !clearGuestCart()) {
        setCartStatus("The account cart synced, but this browser could not clear its saved guest cart.", "error");
    } else {
        setCartStatus("Cart synced to your account.", "success");
    }
    replaceCartItems(payload.items);
}

let lastLoadedOrders: Order[] = [];

ordersList?.addEventListener("click", (event) => {
    const cancelBtn = (event.target as Element).closest<HTMLButtonElement>("[data-cancel-order-id]");
    if (cancelBtn) {
        if (cancelBtn.disabled) return;
        const orderId = cancelBtn.dataset.cancelOrderId;
        if (!orderId) return;
        const card = cancelBtn.closest<HTMLElement>(".order-card");
        let errorNote = card?.querySelector<HTMLElement>(".order-action-error") || null;
        if (errorNote) errorNote.hidden = true;
        const originalText = cancelBtn.textContent || "Cancel order";
        cancelBtn.disabled = true;
        cancelBtn.textContent = "Cancelling...";
        void postJson(`/api/orders/${encodeURIComponent(orderId)}/cancel`, {}).then(async () => {
            await Promise.all([loadAccountOrders(), loadCartCatalog()]);
        }).catch((error) => {
            cancelBtn.disabled = false;
            cancelBtn.textContent = originalText;
            if (card) {
                if (!errorNote) {
                    errorNote = document.createElement("p");
                    errorNote.className = "order-action-error";
                    errorNote.setAttribute("role", "alert");
                    card.append(errorNote);
                }
                errorNote.textContent = `Could not cancel order: ${error.message}`;
                errorNote.hidden = false;
            }
            console.error("Could not cancel FrostBite order:", error);
        });
        return;
    }

    const btn = (event.target as Element).closest<HTMLButtonElement>("[data-reorder-index]");
    if (!btn || cartBusy) return;
    const order = lastLoadedOrders[Number(btn.dataset.reorderIndex)];
    if (!order || !Array.isArray(order.items)) return;

    let added = 0;
    for (const line of order.items) {
        const product = cartCatalog.find((p) => p.name === line.name);
        const variant = product?.variants.find((v) => v.size_label === line.sizeLabel) || product?.variants[0];
        if (product && variant && variant.stock_qty > 0) {
            const existing = cart.find((c) => c.variantId === variant.variant_id);
            if (existing) {
                existing.quantity = Math.min(20, variant.stock_qty, existing.quantity + line.quantity);
            } else {
                cart.push({
                    variantId: variant.variant_id,
                    productId: product.product_id,
                    name: product.name,
                    sizeLabel: variant.size_label,
                    quantityMl: variant.quantity_ml,
                    unitPriceInr: variant.price_inr,
                    quantity: Math.min(20, variant.stock_qty, line.quantity),
                    stockQty: variant.stock_qty
                });
            }
            added += 1;
        }
    }
    if (added > 0) {
        hideOrderReceipt();
        renderCart();
        openCart();
        void commitCartChange(copyCart());
    }
});

async function loadAccountOrders() {
    if (!currentUser) return;
    accountOrders.innerHTML = '<li class="orders-loading">Loading recent orders...</li>';
    if (ordersList) ordersList.innerHTML = '<p class="orders-loading">Loading your order history...</p>';
    try {
        const payload = await apiRequest("/api/orders");
        lastLoadedOrders = payload.orders || [];
        accountOrders.innerHTML = lastLoadedOrders.length
            ? lastLoadedOrders.map((order) => `
                <li>
                    <strong>${escapeHtml(order.orderNumber)}${order.status === "cancelled" ? " · Cancelled" : ""}</strong>
                    <span>${formatDate(order.createdAt)} · ${formatPrice(order.totalInr)}</span>
                </li>
            `).join("")
            : '<li class="orders-empty">No orders yet.</li>';
        renderOrders(lastLoadedOrders);
    } catch (error) {
        accountOrders.innerHTML = '<li class="orders-empty">Order history is unavailable.</li>';
        if (ordersList) ordersList.innerHTML = `<p class="orders-error">Could not load orders: ${escapeHtml(error.message)}</p>`;
        accountMessage.textContent = `Could not load orders: ${error.message}`;
        console.error("Could not load FrostBite orders:", error);
    }
}

async function initializeAccount() {
    if (!isDeliveryPage) hydrateGuestCart();
    try {
        const payload = await apiRequest("/api/auth/me");
        currentUser = payload.user;
        if (!currentUser && !isLoginPage && !isDeliveryPage) {
            window.location.replace(`/login.html?next=${encodeURIComponent(window.location.pathname + window.location.search)}`);
            return;
        }
        if (isDeliveryPage) return;
        updateAccountPanel();
        syncAddressAndEtaUi(true);
        if (currentUser) {
            try {
                await restoreAccountCart();
            } catch (error) {
                setCartStatus(`Could not sync your account cart: ${error.message}`, "error");
                console.error("Could not restore the FrostBite account cart:", error);
            }
            await loadAccountOrders();
            if (!currentUser.name) {
                openLogin();
                accountNameInput.focus();
            }
        }
    } catch (error) {
        setCartStatus(`Account status could not be checked: ${error.message}`, "error");
        console.error("Could not initialize the FrostBite account:", error);
    }
    renderCart();
}

async function loadAppConfig() {
    const config = await apiRequest("/api/config");
    authProvider = config.authProvider;
    if (authEnvironmentNote) {
        authEnvironmentNote.textContent = authProvider === "firebase"
            ? "Firebase Authentication is enabled for this project. The order timeline is simulated; no delivery is arranged."
            : "Passwords are stored securely as salted hashes.";
    }
    setAuthMode(authMode);
}

document.querySelector("#open-login")?.addEventListener("click", openLogin);
document.querySelector("#close-login")?.addEventListener("click", closeLogin);
if (ordersSignInButton) {
    ordersSignInButton.addEventListener("click", openLogin);
}
document.querySelector(".account-orders-link")?.addEventListener("click", closeLogin);

if (isLoginPage && loginMessage) {
    if (pageParams.get("google_setup") === "1") {
        loginMessage.textContent = "Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env to enable Google Sign-In, or sign in with email or username below.";
    } else if (pageParams.get("google_error")) {
        loginMessage.textContent = "Google sign-in could not be completed. Please try again or sign in with email or username.";
    }
}

loginOverlay?.addEventListener("click", (event) => {
    if (event.target === loginOverlay) closeLogin();
});

document.querySelectorAll<HTMLButtonElement>("[data-auth-mode]").forEach((button) => {
    button.addEventListener("click", () => {
        setAuthMode(button.dataset.authMode);
        if (!currentUser) {
            setLoginMood(
                "wave",
                button.dataset.authMode === "register"
                    ? "New scoop lover? Let's get you started!"
                    : LOGIN_MOOD_COPY.wave
            );
        }
    });
});

loginPassword?.addEventListener("focus", () => {
    setLoginMood("peek", "No peeking at your password!");
});

loginPassword?.addEventListener("blur", () => {
    if (!currentUser) {
        setLoginMood(
            "wave",
            authMode === "register"
                ? "New scoop lover? Let's get you started!"
                : LOGIN_MOOD_COPY.wave
        );
    }
});

avatarPicker?.addEventListener("click", (event) => {
    const button = (event.target as Element).closest<HTMLButtonElement>("[data-avatar-id]");
    if (!button || !currentUser || avatarBusy) return;
    const avatarId = button.dataset.avatarId;
    if (!avatarId || !VALID_AVATAR_IDS.has(avatarId)) return;

    avatarBusy = true;
    avatarPicker.querySelectorAll<HTMLButtonElement>("[data-avatar-id]").forEach((option) => {
        option.disabled = true;
    });
    if (accountMessage) accountMessage.textContent = "Updating Frosty alias...";
    void postJson("/api/profile", { avatarId }).then((payload) => {
        currentUser = payload?.user
            ? { ...payload.user, avatarId: payload.user.avatarId || avatarId }
            : { ...currentUser, avatarId };
        updateAccountPanel();
        if (accountMessage) accountMessage.textContent = "Frosty alias updated!";
    }).catch((error) => {
        if (accountMessage) accountMessage.textContent = `Could not update Frosty alias: ${error.message}`;
        console.error("Could not update Frosty avatar:", error);
    }).finally(() => {
        avatarBusy = false;
        avatarPicker.querySelectorAll<HTMLButtonElement>("[data-avatar-id]").forEach((option) => {
            option.disabled = false;
        });
    });
});

async function completeAuthenticatedSession(statusMessage: string) {
    updateAccountPanel();
    syncAddressAndEtaUi(true);
    setLoginMood(
        "celebrate",
        authMode === "register"
            ? "Yay! Your FrostBite account is ready!"
            : LOGIN_MOOD_COPY.celebrate
    );
    accountMessage.textContent = statusMessage;
    try {
        await restoreAccountCart();
    } catch (error) {
        setCartStatus(`Could not sync your cart: ${error.message}`, "error");
        accountMessage.textContent = "You are signed in, but the cart could not be synced.";
        console.error("Could not sync the FrostBite account cart:", error);
    }
    if (isLoginPage) {
        window.location.assign(getSafeNextUrl());
        return;
    }
    await loadAccountOrders();
    closeLogin();
    if (!currentUser.name) {
        openLogin();
        accountNameInput.focus();
    }
}

document.querySelector("#login-form")?.addEventListener("submit", (event) => {
    event.preventDefault();
    loginName?.removeAttribute("aria-invalid");
    loginUsername?.removeAttribute("aria-invalid");
    loginEmail?.removeAttribute("aria-invalid");
    loginPassword?.removeAttribute("aria-invalid");

    const email = loginEmail.value.trim();
    const password = loginPassword.value;
    const name = loginName.value.trim();
    const username = loginUsername ? loginUsername.value.trim() : "";

    if (authMode === "register") {
        if (!name || name.length > 80 || !loginName.validity.valid) {
            loginName.setAttribute("aria-invalid", "true");
            loginMessage.textContent = "Enter your name (up to 80 characters).";
            loginName.focus();
            setLoginMood("oops", "Oops! Please check your name.");
            return;
        }
        if (!USERNAME_PATTERN.test(username)) {
            loginUsername?.setAttribute("aria-invalid", "true");
            loginMessage.textContent = "Username must be 3–30 characters using letters, numbers, dots, underscores, or hyphens.";
            loginUsername?.focus();
            setLoginMood("oops", "Oops! Please check your username.");
            return;
        }
        if (!email || email.length > 254 || !EMAIL_PATTERN.test(email) || !loginEmail.validity.valid) {
            loginEmail.setAttribute("aria-invalid", "true");
            loginMessage.textContent = "Enter a valid email address.";
            loginEmail.focus();
            setLoginMood("oops", "Oops! Enter a valid email address.");
            return;
        }
    } else if (!email || email.length > 254) {
        loginEmail.setAttribute("aria-invalid", "true");
        loginMessage.textContent = "Enter your email address or username.";
        loginEmail.focus();
        setLoginMood("oops", "Oops! Enter your email or username.");
        return;
    }

    if (password.length < 8 || password.length > 128 || !password.trim()) {
        loginPassword.setAttribute("aria-invalid", "true");
        loginMessage.textContent = "Password must be 8 to 128 characters and cannot be blank.";
        loginPassword.focus();
        setLoginMood("oops", "Oops! Check your password length.");
        return;
    }

    loginSubmit.disabled = true;
    loginMessage.textContent = authMode === "register"
        ? "Creating your account..."
        : "Signing in...";
    const endpoint = authMode === "register" ? "/api/auth/register" : "/api/auth/login";
    const credentials: { email: string; password: string; name?: string; username?: string } = authMode === "register"
        ? { email, username, name, password }
        : { email, password };
    void postJson(endpoint, credentials).then(async (payload) => {
        currentUser = payload.user;
        loginPassword.value = "";
        loginName.value = "";
        if (loginUsername) loginUsername.value = "";
        await completeAuthenticatedSession(
            authMode === "register" ? "Account created." : "You are signed in."
        );
    }).catch((error) => {
        loginMessage.textContent = error.message;
        setLoginMood(
            "oops",
            authMode === "register"
                ? "Oops! Could not create your account."
                : "Oops! Sign-in didn't match."
        );
        console.error("FrostBite sign-in failed:", error);
    }).finally(() => {
        loginSubmit.disabled = false;
    });
});

accountNameForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!accountNameInput.validity.valid) {
        accountNameInput.setAttribute("aria-invalid", "true");
        accountNameMessage.textContent = "Enter your name (up to 80 characters).";
        accountNameInput.focus();
        return;
    }

    const saveButton = document.querySelector<HTMLButtonElement>("#save-account-name");
    saveButton.disabled = true;
    accountNameMessage.textContent = "Saving your name...";
    void postJson("/api/profile", { name: accountNameInput.value.trim() }).then((payload) => {
        currentUser = {
            ...(currentUser as StoreUser),
            ...(payload.user || {}),
            name: payload?.user?.name || accountNameInput.value.trim()
        };
        accountNameInput.value = "";
        accountNameInput.removeAttribute("aria-invalid");
        updateAccountPanel();
        syncAddressAndEtaUi(true);
        accountMessage.textContent = "Your name has been saved.";
    }).catch((error) => {
        accountNameMessage.textContent = `Could not save your name: ${error.message}`;
        console.error("Could not save the FrostBite account name:", error);
    }).finally(() => {
        saveButton.disabled = false;
    });
});

logoutButton?.addEventListener("click", () => {
    logoutButton.disabled = true;
    void postJson("/api/auth/logout", {}).then(() => {
        currentUser = null;
        accountNameInput.value = "";
        accountNameMessage.textContent = "";
        cart.splice(0, cart.length);
        closePaymentDesk();
        hideOrderReceipt();
        if (!isLoginPage) {
            window.location.replace("/login.html");
            return;
        }
        updateAccountPanel();
        syncAddressAndEtaUi(true);
        renderCart();
        accountMessage.textContent = "";
        setCartStatus("Signed out. Your account cart remains saved.", "success");
        setAuthMode("login");
    }).catch((error) => {
        accountMessage.textContent = `Could not sign out: ${error.message}`;
        console.error("FrostBite sign-out failed:", error);
    }).finally(() => {
        logoutButton.disabled = false;
    });
});

function validateOrderNumber(val: string): string | null {
    const normalized = val.trim().toUpperCase();
    if (!normalized) {
        return "Enter the FrostBite order number (e.g. FB-XXXXXXXX).";
    }
    if (!/^FB-[A-Z0-9-]{4,32}$/.test(normalized)) {
        return "Enter a valid order number starting with FB- (e.g. FB-XXXXXXXX).";
    }
    return null;
}

function validateDeliveryOtp(val: string): string | null {
    const trimmed = val.trim();
    if (!trimmed) {
        return "Enter the customer's 4-digit delivery OTP.";
    }
    if (!/^\d{4}$/.test(trimmed)) {
        return "Delivery OTP must be exactly 4 digits.";
    }
    return null;
}

function renderDeliveryVerifiedSummary(order: Order | null, fallbackOrderNumber: string, fallbackPhone: string) {
    const summaryEl = document.querySelector<HTMLElement>("#delivery-verified-summary");
    if (!summaryEl) return;

    const orderNum = order?.orderNumber || fallbackOrderNumber;
    const phone = order?.customerPhone || fallbackPhone;
    const itemsMarkup = Array.isArray(order?.items) && order.items.length
        ? `<ul class="order-receipt-items">${order.items.map((item) => `
            <li>
                <span>${escapeHtml(item.name)} · ${escapeHtml(item.sizeLabel)} × ${item.quantity}</span>
                <strong>${formatPrice(item.lineTotalInr ?? item.unitPriceInr * item.quantity)}</strong>
            </li>
        `).join("")}</ul>`
        : "";
    const totalMarkup = typeof order?.totalInr === "number"
        ? `<div class="order-receipt-total"><span>Order total</span><strong>${formatPrice(order.totalInr)}</strong></div>`
        : "";

    summaryEl.innerHTML = `
        <div class="delivery-verified-header">
            <img class="delivery-celebrate-avatar" src="assets/avatars/celebrate.webp"
                alt="Frosty celebrating completed delivery" width="56" height="56" decoding="async">
            <div>
                <span class="otp-verified-badge">✓ Delivery OTP Verified</span>
                <h2>${escapeHtml(orderNum)}</h2>
            </div>
        </div>
        <div class="delivery-verified-meta">
            <p><strong>Customer Mobile:</strong> ${escapeHtml(phone)}</p>
            ${order?.paymentMethod ? `<p><strong>Payment:</strong> ${escapeHtml(formatPaymentMethodLabel(order.paymentMethod))}</p>` : ""}
        </div>
        ${itemsMarkup}
        ${totalMarkup}
    `;
    summaryEl.hidden = false;
}

function initializeDeliveryVerification() {
    const form = document.querySelector<HTMLFormElement>("#delivery-verify-form");
    const orderInput = document.querySelector<HTMLInputElement>("#delivery-order-number");
    const phoneInput = document.querySelector<HTMLInputElement>("#delivery-phone");
    const otpInput = document.querySelector<HTMLInputElement>("#delivery-otp");
    const submitBtn = document.querySelector<HTMLButtonElement>("#delivery-verify-submit");
    const statusBanner = document.querySelector<HTMLElement>("#delivery-verify-status");
    const summaryCard = document.querySelector<HTMLElement>("#delivery-verified-summary");
    const mascotImg = document.querySelector<HTMLImageElement>("#delivery-mascot");
    const errorOrderEl = document.querySelector<HTMLElement>("#error-delivery-order");
    const errorPhoneEl = document.querySelector<HTMLElement>("#error-delivery-phone");
    const errorOtpEl = document.querySelector<HTMLElement>("#error-delivery-otp");

    if (!form || !orderInput || !phoneInput || !otpInput) return;

    const urlOrder = (pageParams.get("order") || "").trim().toUpperCase();
    const urlPhone = (pageParams.get("phone") || "").trim();
    if (urlOrder && !orderInput.value) {
        orderInput.value = urlOrder;
    }
    if (urlPhone && !phoneInput.value) {
        phoneInput.value = urlPhone;
    }

    const setStatusBanner = (message: string, kind: "success" | "error" | "") => {
        if (!statusBanner) return;
        if (!message) {
            statusBanner.hidden = true;
            statusBanner.textContent = "";
            statusBanner.classList.remove("is-success", "is-error");
            return;
        }
        statusBanner.hidden = false;
        statusBanner.textContent = message;
        statusBanner.classList.toggle("is-success", kind === "success");
        statusBanner.classList.toggle("is-error", kind === "error");
    };

    orderInput.addEventListener("input", () => {
        setFieldError(orderInput, errorOrderEl, null);
    });
    orderInput.addEventListener("blur", () => {
        setFieldError(orderInput, errorOrderEl, validateOrderNumber(orderInput.value));
    });

    phoneInput.addEventListener("input", () => {
        setFieldError(phoneInput, errorPhoneEl, null);
    });
    phoneInput.addEventListener("blur", () => {
        setFieldError(phoneInput, errorPhoneEl, validatePhone(phoneInput.value));
    });

    otpInput.addEventListener("input", () => {
        const digits = otpInput.value.replace(/\D/g, "").slice(0, 4);
        if (otpInput.value !== digits) {
            otpInput.value = digits;
        }
        setFieldError(otpInput, errorOtpEl, null);
    });
    otpInput.addEventListener("blur", () => {
        setFieldError(otpInput, errorOtpEl, validateDeliveryOtp(otpInput.value));
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const orderErr = validateOrderNumber(orderInput.value);
        const phoneErr = validatePhone(phoneInput.value);
        const otpErr = validateDeliveryOtp(otpInput.value);

        setFieldError(orderInput, errorOrderEl, orderErr);
        setFieldError(phoneInput, errorPhoneEl, phoneErr);
        setFieldError(otpInput, errorOtpEl, otpErr);

        const firstInvalid = orderErr
            ? { el: orderInput, msg: orderErr }
            : phoneErr
                ? { el: phoneInput, msg: phoneErr }
                : otpErr
                    ? { el: otpInput, msg: otpErr }
                    : null;
        if (firstInvalid) {
            firstInvalid.el.focus();
            setStatusBanner(firstInvalid.msg, "error");
            return;
        }

        const orderNumber = orderInput.value.trim().toUpperCase();
        const phone = normalizePhone(phoneInput.value);
        const otp = otpInput.value.trim();

        orderInput.value = orderNumber;
        if (summaryCard) summaryCard.hidden = true;
        if (mascotImg) {
            mascotImg.src = "assets/mascot/frosty-delivery.webp";
            mascotImg.alt = "Frosty delivering a cold-chain FrostBite ice cream box";
        }
        setStatusBanner("Verifying delivery OTP...", "");

        const originalButtonText = submitBtn?.textContent || "Verify OTP & Complete Delivery";
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.textContent = "Verifying OTP...";
        }

        try {
            const payload = await postJson("/api/delivery/verify-otp", {
                orderNumber,
                phone,
                otp
            });
            const verifiedOrder = (payload?.order || (payload?.orderNumber ? payload : null)) as Order | null;
            const successMsg = payload?.message || `OTP verified! Order ${verifiedOrder?.orderNumber || orderNumber} delivered.`;

            setStatusBanner(successMsg, "success");
            if (mascotImg) {
                mascotImg.src = "assets/avatars/celebrate.webp";
                mascotImg.alt = "Frosty celebrating verified delivery";
            }
            renderDeliveryVerifiedSummary(verifiedOrder, orderNumber, phone);
            otpInput.value = "";
        } catch (error) {
            const msg = error?.message || "Could not verify delivery OTP.";
            setStatusBanner(msg, "error");
            if (summaryCard) summaryCard.hidden = true;
            if (mascotImg) {
                mascotImg.src = "assets/mascot/frosty-delivery.webp";
                mascotImg.alt = "Frosty delivering a cold-chain FrostBite ice cream box";
            }
        } finally {
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.textContent = originalButtonText;
            }
        }
    });
}

async function initializeStorefront() {
    try {
        if (isDeliveryPage) {
            document.title = "Delivery Partner OTP Verification | FrostBite Creamery";
            initializeDeliveryVerification();
            await initializeAccount();
            return;
        }
        await loadAppConfig();
        await loadCategories();
        if (isOrdersPage) {
            document.title = "My Orders | FrostBite Creamery";
        } else if (isProductPage) {
            document.title = "Ice Cream | FrostBite Creamery";
        } else if (isSearchPage) {
            const query = searchInput.value.trim();
            const categoryName = categorySelect.selectedOptions[0]?.textContent || "";
            document.querySelector("#catalog-title").textContent = query
                ? `Results for "${query}"`
                : categorySelect.value ? `${categoryName} flavours` : "All flavours";
            document.title = query
                ? `Search results for ${query} | FrostBite Creamery`
                : "Flavours | FrostBite Creamery";
        }
        const startupTasks = [loadCartCatalog()];
        if (!isOrdersPage && !isProductPage && !isLoginPage && !isDeliveryPage) startupTasks.push(loadCatalog());
        await Promise.all(startupTasks);
        if (isProductPage) renderProductDetailPage();
        await initializeAccount();
    } catch (error) {
        if (isProductPage && (productDetailError || productDetailLoading)) {
            productDetailPage.hidden = false;
            showProductDetailError(
                "Could not load flavour",
                `Could not load product details: ${error.message}`
            );
        }
        if (catalogStatus) {
            catalogStatus.classList.add("error");
            catalogStatus.textContent = `Could not connect to the FrostBite API: ${error.message}`;
        } else if (ordersList) {
            ordersList.innerHTML = `<p class="orders-error">Could not connect to the FrostBite API: ${escapeHtml(error.message)}</p>`;
        }
        console.error("Could not initialize FrostBite storefront:", error);
    }
}

initializeStorefront();
