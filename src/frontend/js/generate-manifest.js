const fs = require("fs");
const path = require("path");

// Đường dẫn tới thư mục chứa 218 ảnh sản phẩm
const productsDir = path.join(__dirname, "..", "public", "products");
// Đường dẫn file JSON sẽ xuất ra
const outputFile = path.join(__dirname, "..", "public", "products-manifest.json");
const nestedOutputFile = path.join(productsDir, "manifest.json");
const validExts = new Set([".webp", ".png", ".jpg", ".jpeg", ".gif"]);
const uploadedIndexFile = "C:/Users/LENOVO/Downloads/index (1).html";

if (!fs.existsSync(productsDir)) {
  console.error("Không tìm thấy thư mục:", productsDir);
  process.exit(1);
}

const files = fs.readdirSync(productsDir)
  .filter((file) => validExts.has(path.extname(file).toLowerCase()))
  .sort((a, b) => a.localeCompare(b, "vi"));

const normalizeText = (value) =>
  String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

const priceCatalog = new Map();
if (fs.existsSync(uploadedIndexFile)) {
  const uploadedHtml = fs.readFileSync(uploadedIndexFile, "utf8");
  const productPattern = /P\("([^"]+)","([^"]+)","([^"]+)",(\d+),(\d+),(\d+)/g;
  let match;
  while ((match = productPattern.exec(uploadedHtml)) !== null) {
    priceCatalog.set(normalizeText(match[2]), {
      gia: Number(match[4]),
      cu: Number(match[5]),
      giam: Number(match[6]),
      dvt: match[3]
    });
  }
}

const dbProductPrices = new Map([
  [normalizeText("Panadol Extra"), 1500],
  [normalizeText("Augmentin 625mg"), 18000],
  [normalizeText("Boganic Forte"), 2200],
  [normalizeText("Berberin BM"), 5000],
  [normalizeText("Amlodipin 5mg"), 35000],
  [normalizeText("Paracetamal"), 5000]
]);

function findCatalogPrice(name) {
  const normalizedName = normalizeText(name);
  if (dbProductPrices.has(normalizedName)) {
    return { gia: dbProductPrices.get(normalizedName), cu: 0, giam: 0 };
  }

  if (priceCatalog.has(normalizedName)) return priceCatalog.get(normalizedName);

  let best = null;
  let bestLength = 0;
  for (const [catalogName, catalogPrice] of priceCatalog.entries()) {
    if (normalizedName.includes(catalogName) || catalogName.includes(normalizedName)) {
      const length = Math.min(normalizedName.length, catalogName.length);
      if (length > bestLength) {
        best = catalogPrice;
        bestLength = length;
      }
    }
  }
  return best;
}

function fallbackPrice(name, index) {
  const isMedicine = /thuoc|vien|vien nang|ong|chai|siro|paracetamol|ibuprofen|cetirizin/i.test(name);
  const seed = [...normalizeText(name)].reduce((sum, char) => sum + char.charCodeAt(0), index);
  const gia = isMedicine
    ? 25000 + (seed % 180) * 1000
    : 55000 + (seed % 300) * 1000;
  return { gia, cu: gia + 15000 + (seed % 80) * 1000, giam: 10 + (seed % 16) };
}

const products = files.map((file, index) => {
  const ext = path.extname(file);
  const nameWithoutExt = path.basename(file, ext).trim();
  const catalogPrice = findCatalogPrice(nameWithoutExt) || fallbackPrice(nameWithoutExt, index);
  const cu = Number(catalogPrice.cu || 0);
  const gia = Number(catalogPrice.gia || 0);
  const giam = Number(catalogPrice.giam || (cu > gia && gia > 0 ? Math.round(((cu - gia) / cu) * 100) : 0));
  const isMedicine = /thuoc|vien|vien nang|ong|chai|siro|paracetamol|ibuprofen|cetirizin/i.test(nameWithoutExt);
  const brand = nameWithoutExt.split(/\s+/).slice(-2).join(" ");
  const stock = 25 + ((index * 17) % 176);

  return {
    ma: "SP" + String(index + 1).padStart(3, "0"), // SP001, SP002...
    ten: nameWithoutExt,
    dvt: catalogPrice.dvt || "Hộp",
    gia,
    cu,
    giam,
    stock,
    tonKho: stock,
    promo: "",
    tab: isMedicine ? "thuoc" : "tpcn",
    sub: "Tất cả sản phẩm",
    origin: "Việt Nam",
    brand: brand || "GPP",
    aud: ["Người trưởng thành"],
    // Đường dẫn URL tĩnh trên web (encodeURIComponent xử lý tên tiếng Việt có dấu & khoảng trắng)
    img: `/public/products/${encodeURIComponent(file)}`
  };
});

fs.writeFileSync(outputFile, JSON.stringify(products, null, 2), "utf-8");

const nestedProducts = products.map((product, index) => ({
  ma: "P" + String(index + 1).padStart(3, "0"),
  ten: product.ten,
  file: files[index],
  url: product.img,
  dvt: product.dvt,
  gia: product.gia,
  cu: product.cu,
  giam: product.giam,
  stock: product.stock,
  tonKho: product.tonKho,
  brand: product.brand
}));

fs.writeFileSync(nestedOutputFile, JSON.stringify(nestedProducts, null, 2), "utf-8");
console.log(`Đã tạo xong ${products.length} sản phẩm tại: ${outputFile}`);
console.log(`Đã đồng bộ manifest trang chủ tại: ${nestedOutputFile}`);