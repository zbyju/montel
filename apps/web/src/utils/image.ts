import type { ImageElInfo } from "../types/element.types";

export function getImageDisplayWidth(image: ImageElInfo) {
  const source = image.image;
  const width = Number.parseInt(image.width ?? "", 10) || source.width;
  const height = Number.parseInt(image.height ?? "", 10);
  const ratio = height ? width / height : source.width / source.height;

  return Math.min(
    width,
    image.maxWidth ?? Infinity,
    (image.maxHeight ?? Infinity) * ratio,
  );
}
