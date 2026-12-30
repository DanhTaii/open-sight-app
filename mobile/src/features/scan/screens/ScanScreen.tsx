import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, AppState, Pressable, SafeAreaView, StatusBar, Text, useWindowDimensions, View } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { useFocusEffect, useRouter } from 'expo-router';
import * as Speech from 'expo-speech';
import { ScanStyle as s } from './ScanScreen.styles';
import { useAnalyzeImage } from '@/features/scan/hooks/useAnalyzeImage';
import { inspectPreview, Preview, previewGuidance, removeTemporaryFile } from '@/features/scan/services/PreviewService';

const readyMessage = 'Đưa tài liệu vào khung quét.';

export default function ScanScreen() {
  const router = useRouter();
  const { fontScale } = useWindowDimensions();
  const camera = useRef<CameraView>(null);
  const [permission, requestPermission] = useCameraPermissions();
  const [ready, setReady] = useState(false);
  const [focused, setFocused] = useState(false);
  const [active, setActive] = useState(AppState.currentState === 'active');
  const [automatic, setAutomatic] = useState(true);
  const [capturing, setCapturing] = useState(false);
  const [guidance, setGuidance] = useState(readyMessage);
  const [error, setError] = useState('');
  const cameraBusy = useRef(false);
  const captureLock = useRef(false);
  const lastSpoken = useRef({ text: '', time: 0 });
  const { analyze, isProcessing } = useAnalyzeImage();

  useFocusEffect(useCallback(() => {
    setFocused(true);
    return () => {
      setFocused(false);
      setReady(false);
      void Speech.stop();
    };
  }, []));
  useEffect(() => {
    const listener = AppState.addEventListener('change', state => {
      setActive(state === 'active');
      if (state !== 'active') setReady(false);
    });
    return () => listener.remove();
  }, []);

  const announce = useCallback((message: string) => {
    const now = Date.now();
    const interval = lastSpoken.current.text === message ? 15000 : 7000;
    if (now - lastSpoken.current.time < interval) return;
    lastSpoken.current = { text: message, time: now };
    void Speech.stop().then(() => Speech.speak(message, { language: 'vi-VN', rate: 0.95 }));
  }, []);

  const capture = useCallback(async () => {
    if (!camera.current || !ready || captureLock.current || cameraBusy.current) return;
    captureLock.current = true;
    cameraBusy.current = true;
    setCapturing(true);
    setError('');
    let uri: string | undefined;
    try {
      void Speech.stop();
      const photo = await camera.current.takePictureAsync({ quality: 0.9, shutterSound: false });
      uri = photo.uri;
      cameraBusy.current = false;
      const result = await analyze(uri);
      if (!result) return;
      if (!result.full_text.trim()) {
        const message = 'Không nhận diện được văn bản. Hãy quét lại tài liệu.';
        setError(message);
        setAutomatic(false);
        void Speech.stop().then(() => Speech.speak(message, { language: 'vi-VN' }));
        return;
      }
      router.push('/reading');
    } catch {
      setError('Không thể xử lý tài liệu. Kiểm tra kết nối và thử lại.');
      setAutomatic(false);
    } finally {
      if (uri) removeTemporaryFile(uri);
      cameraBusy.current = false;
      captureLock.current = false;
      setCapturing(false);
    }
  }, [analyze, ready, router]);

  useEffect(() => {
    if (!automatic || !focused || !active || !ready || capturing || isProcessing) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    let previous: Preview | null = null;
    let stable = 0;
    let failures = 0;
    const tick = async () => {
      if (cancelled) return;
      if (!camera.current || cameraBusy.current || captureLock.current) {
        timer = setTimeout(tick, 1500);
        return;
      }
      let uri: string | undefined;
      try {
        cameraBusy.current = true;
        const photo = await camera.current.takePictureAsync({ quality: 0.55, shutterSound: false });
        uri = photo.uri;
        const preview = await inspectPreview(uri);
        if (cancelled) return;
        failures = 0;
        const hint = previewGuidance(preview, previous);
        stable = hint || !previous ? 0 : stable + 1;
        previous = preview;
        setGuidance(hint ?? 'Đã thấy tài liệu. Giữ yên để tự chụp.');
        if (hint) announce(hint);
        if (stable >= 2) {
          cameraBusy.current = false;
          await capture();
          return;
        }
      } catch {
        failures++;
        if (!cancelled && failures >= 3) {
          setAutomatic(false);
          setError('Không thể xem trước tự động. Bạn có thể nhấn Chụp và đọc.');
          return;
        }
      } finally {
        if (uri) removeTemporaryFile(uri);
        cameraBusy.current = false;
      }
      if (!cancelled) timer = setTimeout(tick, 1500);
    };
    timer = setTimeout(tick, 800);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [automatic, focused, active, ready, capturing, isProcessing, announce, capture]);

  if (!permission || !permission.granted) {
    return <SafeAreaView style={s.permissionSafeArea}>
      <View style={s.permissionContent}>
        <Text style={s.permissionTitle}>OpenSight cần quyền camera để quét tài liệu.</Text>
        <Pressable accessibilityRole="button" style={s.permissionButton} onPress={requestPermission}>
          <Text style={s.permissionButtonText}>Cho phép sử dụng camera</Text>
        </Pressable>
        {permission && !permission.canAskAgain && <Text style={s.description}>Hãy cấp quyền camera trong Cài đặt của thiết bị.</Text>}
      </View>
    </SafeAreaView>;
  }
  const busy = capturing || isProcessing;
  const statusMessage = error || (automatic ? guidance : 'Chụp thủ công khi tài liệu rõ nét.');
  // Reserve the same space for every message so the camera never resizes
  // when guidance changes. Respect the device's accessibility font scale.
  const statusHeight = Math.ceil(24 * fontScale * 3 + 16);
  return <SafeAreaView style={s.safeArea}>
    <StatusBar barStyle="dark-content" />
    <View style={s.header}><Text style={s.logoText}>OpenSight</Text></View>
    <View style={s.content}>
      <Text style={s.title}>Quét tài liệu</Text>
      <Text style={s.description}>Đưa tài liệu vào khung để nhận diện văn bản.</Text>
      <View style={s.cameraWrapper}>
        {focused && active && <CameraView ref={camera} style={s.camera} facing="back"
          onCameraReady={() => setReady(true)} onMountError={() => setError('Không mở được camera.')} />}
        <View pointerEvents="none" style={s.scanFrame} />
      </View>
      <View style={[s.guidanceArea, { height: statusHeight }]}>
        <Text accessibilityLiveRegion={error ? 'assertive' : 'polite'}
          accessibilityRole={error ? 'alert' : undefined} accessibilityLabel={statusMessage}
          numberOfLines={3} style={[s.guidance, error && s.guidanceError]}>
          {statusMessage}
        </Text>
      </View>
      <Pressable accessibilityRole="switch" accessibilityState={{ checked: automatic }} disabled={busy}
        onPress={() => { setAutomatic(!automatic); setError(''); setGuidance(readyMessage); }}
        style={s.modeButton}>
        <Text style={s.modeText}>Tự quét · {automatic ? 'Bật' : 'Tắt'}</Text>
      </Pressable>
      <Pressable accessibilityRole="button" disabled={!ready || busy} onPress={capture}
        style={[s.captureButton, (!ready || busy) && s.captureButtonDisabled]}>
        <Text style={s.captureButtonText}>Chụp và đọc</Text>
      </Pressable>
    </View>
    {busy && <View style={s.loadingOverlay} accessibilityLiveRegion="polite">
      <ActivityIndicator size="large" color="#FFFFFF" />
      <Text style={s.captureButtonText}>Đang nhận diện và xử lý tài liệu...</Text>
    </View>}
  </SafeAreaView>;
}
