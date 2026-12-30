import axios from 'axios';

const AI_API_BASE_URL = 'http://192.168.1.174:8000';

export const api = axios.create({
    baseURL: AI_API_BASE_URL,
    timeout: 12000000, // 2 phút
});