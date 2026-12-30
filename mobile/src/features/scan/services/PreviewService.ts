import { File } from 'expo-file-system';
import { manipulateAsync, SaveFormat } from 'expo-image-manipulator';
import { toByteArray } from 'base64-js';
import { decode } from 'jpeg-js';

const W = 64;
const H = 96;
export interface Preview {
  pixels: Uint8Array;
  box: { x: number; y: number; width: number; height: number } | null;
  sharpness: number;
}

export function removeTemporaryFile(uri: string) {
  try {
    const file = new File(uri);
    if (file.exists) file.delete();
  } catch {
    // A platform may already have removed its temporary image.
  }
}

export async function inspectPreview(uri: string): Promise<Preview> {
  const small = await manipulateAsync(uri, [{ resize: { width: 192 } }], {
    format: SaveFormat.JPEG, compress: 0.75, base64: true,
  });
  try {
    if (!small.base64) throw new Error('Không thể phân tích ảnh xem trước.');
    const image = decode(toByteArray(small.base64), { useTArray: true });
    const pixels = new Uint8Array(W * H);
    const histogram = new Uint32Array(256);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const offset = (Math.floor(y * image.height / H) * image.width + Math.floor(x * image.width / W)) * 4;
        const value = Math.round(0.299 * image.data[offset] + 0.587 * image.data[offset + 1] + 0.114 * image.data[offset + 2]);
        pixels[y * W + x] = value;
        histogram[value]++;
      }
    }
    let laplacian = 0;
    let count = 0;
    for (let y = 1; y < H - 1; y++) {
      for (let x = 1; x < W - 1; x++) {
        const i = y * W + x;
        const edge = 4 * pixels[i] - pixels[i - 1] - pixels[i + 1] - pixels[i - W] - pixels[i + W];
        laplacian += edge * edge;
        count++;
      }
    }
    // Otsu threshold separates bright paper from a darker background.
    const total = pixels.length;
    const sum = histogram.reduce((acc, n, i) => acc + n * i, 0);
    let weight = 0, partial = 0, best = 0, threshold = 0;
    for (let t = 0; t < 255; t++) {
      weight += histogram[t];
      partial += t * histogram[t];
      if (!weight || weight === total) continue;
      const variance = weight * (total - weight) * (partial / weight - (sum - partial) / (total - weight)) ** 2;
      if (variance > best) { best = variance; threshold = t; }
    }
    const visited = new Uint8Array(total);
    let largest = 0;
    let box: Preview['box'] = null;
    for (let i = 0; i < total; i++) {
      if (visited[i] || pixels[i] <= threshold) continue;
      const queue = [i];
      visited[i] = 1;
      let minX = W, maxX = 0, minY = H, maxY = 0;
      for (let n = 0; n < queue.length; n++) {
        const current = queue[n], x = current % W, y = Math.floor(current / W);
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
        const neighbors = [x > 0 ? current - 1 : -1, x < W - 1 ? current + 1 : -1,
          y > 0 ? current - W : -1, y < H - 1 ? current + W : -1];
        for (const next of neighbors) {
          if (next >= 0 && !visited[next] && pixels[next] > threshold) {
            visited[next] = 1; queue.push(next);
          }
        }
      }
      const width = (maxX - minX + 1) / W, height = (maxY - minY + 1) / H;
      const area = width * height;
      if (queue.length > largest && area >= 0.18 && area <= 0.94 && queue.length / (area * total) >= 0.55) {
        largest = queue.length;
        box = { x: minX / W, y: minY / H, width, height };
      }
    }
    return { pixels, box, sharpness: laplacian / count };
  } finally {
    removeTemporaryFile(small.uri);
  }
}

export function previewGuidance(current: Preview, previous: Preview | null) {
  if (!current.box) return 'Đưa tài liệu vào khung quét.';
  const { x, width } = current.box;
  if (x < 0.025) return 'Di chuyển tài liệu sang phải.';
  if (x + width > 0.975) return 'Di chuyển tài liệu sang trái.';
  if (previous) {
    let difference = 0;
    for (let i = 0; i < current.pixels.length; i++) difference += Math.abs(current.pixels[i] - previous.pixels[i]);
    if (difference / current.pixels.length > 13) return 'Điện thoại đang rung lắc. Hãy giữ yên, tránh lắc trái phải.';
  }
  if (current.sharpness < 35) return 'Ảnh có vẻ mờ. Giữ điện thoại ổn định và đủ sáng.';
  return null;
}
