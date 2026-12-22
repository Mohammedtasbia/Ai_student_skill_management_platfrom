/**
 * Offline Study Library storage backed by IndexedDB.
 * Stores downloaded PDF Blobs + metadata locally so students can open and read
 * previously downloaded study materials even with zero internet connectivity.
 */

const DB_NAME = "skillvista_offline_db";
const DB_VERSION = 1;
const STORE_NAME = "study_materials";
const DEFAULT_QUOTA_BYTES = 1024 * 1024 * 1024; // 1 GB local offline budget display

const memoryFallback = new Map();

function hasIndexedDB() {
  return typeof window !== "undefined" && typeof window.indexedDB !== "undefined";
}

function openOfflineDb() {
  return new Promise((resolve, reject) => {
    if (!hasIndexedDB()) {
      resolve(null);
      return;
    }
    const request = window.indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: "id" });
        store.createIndex("saved_at", "saved_at", { unique: false });
        store.createIndex("semester", "semester", { unique: false });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

export function formatBytes(bytes) {
  const num = Number(bytes) || 0;
  if (num < 1024) return `${num} B`;
  if (num < 1024 * 1024) return `${(num / 1024).toFixed(1)} KB`;
  if (num < 1024 * 1024 * 1024) return `${(num / (1024 * 1024)).toFixed(2)} MB`;
  return `${(num / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export async function saveMaterialOffline(metadata, pdfBlob, thumbnailBlob = null) {
  const record = {
    id: metadata.id,
    title: metadata.title,
    description: metadata.description || "",
    subject_name: metadata.subject_name || "General",
    subject_code: metadata.subject_code || null,
    category_name: metadata.category_name || "Notes",
    topic: metadata.topic || "",
    academic_year: metadata.academic_year || "2026-2027",
    semester: metadata.semester || "Semester 1",
    file_name: metadata.file_name || `${metadata.title}.pdf`,
    file_size_bytes: pdfBlob?.size || metadata.file_size_bytes || 0,
    page_count: metadata.page_count || 1,
    saved_at: new Date().toISOString(),
    blob: pdfBlob,
    thumbnail_blob: thumbnailBlob,
  };

  const db = await openOfflineDb();
  if (!db) {
    memoryFallback.set(record.id, record);
    return record;
  }

  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    const store = tx.objectStore(STORE_NAME);
    const req = store.put(record);
    req.onsuccess = () => resolve(record);
    req.onerror = () => reject(req.error);
    tx.oncomplete = () => db.close();
  });
}

export async function listOfflineMaterials() {
  const db = await openOfflineDb();
  if (!db) {
    return Array.from(memoryFallback.values()).sort((a, b) =>
      String(b.saved_at).localeCompare(String(a.saved_at))
    );
  }

  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const store = tx.objectStore(STORE_NAME);
    const req = store.getAll();
    req.onsuccess = () => {
      const items = (req.result || []).sort((a, b) =>
        String(b.saved_at).localeCompare(String(a.saved_at))
      );
      resolve(items);
    };
    req.onerror = () => reject(req.error);
    tx.oncomplete = () => db.close();
  });
}

export async function getOfflineMaterial(id) {
  const db = await openOfflineDb();
  if (!db) {
    return memoryFallback.get(id) || null;
  }

  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readonly");
    const store = tx.objectStore(STORE_NAME);
    const req = store.get(id);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
    tx.oncomplete = () => db.close();
  });
}

export async function removeOfflineMaterial(id) {
  const db = await openOfflineDb();
  if (!db) {
    memoryFallback.delete(id);
    return true;
  }

  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, "readwrite");
    const store = tx.objectStore(STORE_NAME);
    const req = store.delete(id);
    req.onsuccess = () => resolve(true);
    req.onerror = () => reject(req.error);
    tx.oncomplete = () => db.close();
  });
}

export async function getOfflineStorageStats() {
  const items = await listOfflineMaterials();
  const usedBytes = items.reduce(
    (sum, item) => sum + (item.blob?.size || item.file_size_bytes || 0),
    0
  );
  let quotaBytes = DEFAULT_QUOTA_BYTES;
  if (
    typeof navigator !== "undefined" &&
    navigator.storage &&
    typeof navigator.storage.estimate === "function"
  ) {
    try {
      const est = await navigator.storage.estimate();
      if (est?.quota && est.quota > 0) {
        quotaBytes = Math.min(est.quota, DEFAULT_QUOTA_BYTES);
      }
    } catch {
      // keep default display quota
    }
  }
  const usedPercent = quotaBytes > 0 ? Math.min(100, Number(((usedBytes / quotaBytes) * 100).toFixed(2))) : 0;
  return {
    count: items.length,
    usedBytes,
    quotaBytes,
    usedPercent,
  };
}

export function triggerDeviceBlobDownload(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName || "study-material.pdf";
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
