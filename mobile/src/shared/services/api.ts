import { create } from 'axios';

const AI_API_BASE_URL = process.env.EXPO_PUBLIC_AI_API_URL || 'http://192.168.1.174:8000';

export const api = create({
    baseURL: AI_API_BASE_URL,
    timeout: 180000,
});