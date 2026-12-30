import { api } from '@/shared/services/api';

export interface AnalyzeResponse {
  full_text: string;
}

interface OcrResponse {
  image: { filename: string; width: number; height: number };
  metrics: {
    '1_layout_confidence': number;
    '2_text_detection_confidence': number;
    '3_text_recognition_confidence': number;
    '5_summary_model_confidence': number | null;
    '5_summary_grounding_score': number | null;
    total_detected_lines: number;
  };
  doc_type: string | null;
  summary_mode: string | null;
  speech_summary: string | null;
  full_text: string;
  layout: {
    id: number;
    type: string;
    bbox: number[];
    score: number | null;
    order: number;
    text: string;
  }[];
}

export async function analyzeImage(imageUri: string): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append('file', { uri: imageUri, name: 'document.jpg', type: 'image/jpeg' } as unknown as Blob);
  const response = await api.post<OcrResponse>('/ocr', formData);
  return { full_text: response.data.full_text };
}
