import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, SafeAreaView, ScrollView, StatusBar, Text, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import * as Speech from 'expo-speech';
import { getCurrentResult } from '@/features/scan/hooks/useAnalyzeImage';
import { speechParts, VoiceSettings } from './services/DocumentSpeech';
import { ReadingStyle as s } from './ReadingScreen.styles';

export default function ReadingScreen() {
  const router = useRouter();
  const result = getCurrentResult();
  const [speaking, setSpeaking] = useState(false);
  const [speechError, setSpeechError] = useState('');
  const [settings, setSettings] = useState<VoiceSettings>({ rate: 1, pitch: 1, volume: 1 });
  const [voices, setVoices] = useState<Speech.Voice[]>([]);
  const generation = useRef(0);
  const settingsRef = useRef(settings);
  useEffect(() => { settingsRef.current = settings; }, [settings]);

  useEffect(() => {
    let mounted = true;
    void Speech.getAvailableVoicesAsync().then(list => {
      if (mounted) setVoices(list.filter(v => v.language.toLowerCase().startsWith('vi')));
    }).catch(() => {});
    return () => { mounted = false; };
  }, []);

  const stop = useCallback(() => {
    generation.current++;
    setSpeaking(false);
    void Speech.stop();
  }, []);

  const read = useCallback(async (text: string) => {
    const id = ++generation.current;
    await Speech.stop();
    if (generation.current !== id || !text.trim()) return;
    setSpeechError('');
    setSpeaking(true);
    const parts = speechParts(text);
    let index = 0;
    const next = () => {
      if (generation.current !== id) return;
      const part = parts[index++];
      if (!part) { setSpeaking(false); return; }
      const config = settingsRef.current;
      Speech.speak(part.text, {
        language: part.language, rate: config.rate, pitch: config.pitch, volume: config.volume,
        voice: part.language === 'vi-VN' ? config.voice : undefined,
        onDone: next,
        onStopped: () => { if (generation.current === id) setSpeaking(false); },
        onError: () => {
          if (generation.current === id) {
            setSpeaking(false);
            setSpeechError('Không thể phát giọng đọc. Hãy kiểm tra bộ đọc văn bản của thiết bị.');
          }
        },
      });
    };
    next();
  }, []);

  useFocusEffect(useCallback(() => {
    if (result) void read(result.full_text);
    return stop;
  }, [result, read, stop]));

  if (!result) return <SafeAreaView style={s.safeArea}>
    <Text style={s.documentTitle}>Chưa có tài liệu được quét.</Text>
    <Pressable style={s.replayButton} onPress={() => router.replace('/')}><Text style={s.replayText}>Về màn hình quét</Text></Pressable>
  </SafeAreaView>;

  const content = result.full_text;
  const adjust = (key: 'rate' | 'pitch' | 'volume', delta: number) => {
    const min = key === 'volume' ? 0 : 0.5;
    const max = key === 'volume' ? 1 : 2;
    setSettings(old => ({ ...old, [key]: Math.min(max, Math.max(min, Math.round((old[key] + delta) * 10) / 10)) }));
  };
  const nextVoice = () => {
    const index = voices.findIndex(v => v.identifier === settings.voice);
    const next = voices[index + 1];
    setSettings(old => ({ ...old, voice: next?.identifier }));
  };
  return <SafeAreaView style={s.safeArea}>
    <StatusBar barStyle="dark-content" />
    <View style={s.header}>
      <Pressable accessibilityRole="button" onPress={() => router.back()} style={s.backButton}>
        <Text style={s.replayText}>‹ Quay lại</Text>
      </Pressable>
      <Text style={s.headerTitle}>Chi tiết tài liệu</Text>
    </View>
    <ScrollView style={s.content} contentContainerStyle={s.scrollContent}>
      <View style={s.documentCard}>
        <Text style={s.documentTitle}>Văn bản nhận diện</Text>
        <Text selectable style={s.bodyText}>{content}</Text>
      </View>
      <View style={s.documentCard}>
        <Text style={s.documentTitle}>Điều chỉnh giọng đọc</Text>
        {(['rate', 'pitch', 'volume'] as const).map(key => <View key={key} style={s.settingRow}>
          <Text style={s.settingLabel}>{key === 'rate' ? 'Tốc độ' : key === 'pitch' ? 'Cao độ' : 'Âm lượng'} {settings[key].toFixed(1)}</Text>
          <Pressable accessibilityRole="button" accessibilityLabel={'Giảm ' + key} style={s.stepButton} onPress={() => adjust(key, -0.1)}><Text style={s.replayText}>−</Text></Pressable>
          <Pressable accessibilityRole="button" accessibilityLabel={'Tăng ' + key} style={s.stepButton} onPress={() => adjust(key, 0.1)}><Text style={s.replayText}>+</Text></Pressable>
        </View>)}
        <Pressable accessibilityRole="button" disabled={!voices.length} style={s.replayButton} onPress={nextVoice}>
          <Text style={s.replayText}>Giọng Việt · {voices.find(v => v.identifier === settings.voice)?.name || 'Mặc định'}</Text>
        </Pressable>
      </View>
    </ScrollView>
    <View style={s.bottomBar}>
      <Pressable accessibilityRole="button" style={s.primaryPauseButton} onPress={speaking ? stop : () => {
        void read(content);
      }}><Text style={s.primaryPauseText}>{speaking ? 'Dừng đọc' : 'Đọc nội dung'}</Text></Pressable>
      <Pressable accessibilityRole="button" style={s.replayButton} onPress={() => {
        void read(content);
      }}><Text style={s.replayText}>Đọc lại</Text></Pressable>
      <Pressable accessibilityRole="button" style={s.rescanButton} onPress={() => { stop(); router.back(); }}>
        <Text style={s.rescanText}>Quét tài liệu khác</Text>
      </Pressable>
      {!!speechError && <Text accessibilityRole="alert">{speechError}</Text>}
    </View>
  </SafeAreaView>;
}
