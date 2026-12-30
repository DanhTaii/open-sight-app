import { api } from '@/shared/services/api';

export interface AnalyzeResponse {
    text: string;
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