import "@testing-library/jest-dom/vitest";

// jsdom's Blob implementation predates arrayBuffer(), while the application
// and browser runtimes expose the standard method.
if (typeof globalThis.Blob !== "undefined" && !("arrayBuffer" in globalThis.Blob.prototype)) {
  Object.defineProperty(globalThis.Blob.prototype, "arrayBuffer", {
    configurable: true,
    writable: true,
    value(this: Blob): Promise<ArrayBuffer> {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result as ArrayBuffer);
        reader.onerror = () => reject(reader.error);
        reader.readAsArrayBuffer(this);
      });
    },
  });
}
