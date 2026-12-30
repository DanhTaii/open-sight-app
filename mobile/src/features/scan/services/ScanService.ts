import { manipulateAsync, SaveFormat } from "expo-image-manipulator";
import {api} from "@/shared/services/api";
import {AnalyzeResponse} from "@/features/scan/api/ScanApi";

// HÀM CẮT ẢNH ĐỂ LẤY ĐÚNG VỊ TRÍ TRONG KHUNG
export async function cropImageToScanFrame(imageUri: string, imageWidth: number, imageHeight: number): Promise<string> {
    // Tọa độ khung trắng trên ảnh chụp
    const originX = Math.round(imageWidth * 0.08);
    const originY = Math.round(imageHeight * 0.15);

    const cropWidth = Math.round(imageWidth * 0.84);
    const cropHeight = Math.round(imageHeight * 0.7);

    const croppedImage = await manipulateAsync(
        imageUri,
        [
            {
                crop: {
                    originX,
                    originY,
                    width: cropWidth,
                    height: cropHeight,
                },
            },
        ],
        {
            compress: 0.9,
            format: SaveFormat.JPEG,
        },
    );

    return croppedImage.uri;
}

export async function analyzeImage(imageUri: string): Promise<any> {
    const formData = new FormData();

    formData.append('file', {
        uri: imageUri,
        name: 'document.jpg',
        type: 'image/jpeg',
    } as any);

    const response = await api.post<any>(
        '/analyze',
        formData
    );

    return response.data;
}

