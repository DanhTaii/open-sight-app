import { useCallback, useRef, useState } from 'react';
import { analyzeImage, AnalyzeResponse } from '@/features/scan/api/ScanApi';

// Keep large OCR results out of navigation URLs. Results last until the next scan.
let currentResult: AnalyzeResponse | null = null;
export const getCurrentResult = () => currentResult;

export function useAnalyzeImage() {
  const busy = useRef(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const analyze = useCallback(async (uri: string) => {
    if (busy.current) return null;
    busy.current = true;
    setIsProcessing(true);
    try {
      const result = await analyzeImage(uri);
      currentResult = result;
      return result;
    } finally {
      busy.current = false;
      setIsProcessing(false);
    }
  }, []);
  return { analyze, isProcessing };
}
