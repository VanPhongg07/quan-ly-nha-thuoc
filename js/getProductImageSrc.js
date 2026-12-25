const getProductImageSrc = (p) => {
  if (!p) return "";
  if (typeof p.img === "string" && p.img.trim()) return p.img.trim();
  if (typeof p.image === "string" && p.image.trim()) return p.image.trim();
  if (typeof PRODUCT_IMAGES === "object" && PRODUCT_IMAGES && PRODUCT_IMAGES[p.ma]) {
    return PRODUCT_IMAGES[p.ma];
  }
  return `assets/products/${encodeURIComponent(p.ma || "")}.webp`;
};