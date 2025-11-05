// Funciones para Revalorizaciones y QR
import apiClient from './axiosConfig';
import { logAction } from './logService';

export const getRevalorizaciones = async (activoId) => {
    const response = await apiClient.get(`/revalorizaciones/${activoId ? `?activo=${activoId}` : ''}`);
    return response.data;
};

export const createRevalorizacion = async (data) => {
    const response = await apiClient.post('/revalorizaciones/', data);
    await logAction('CREATE: Revalorizacion', { 
        activo_id: data.activo,
        tipo: data.tipo,
        valor: data.valor 
    });
    return response.data;
};

export const getQRCode = async (activoId) => {
    const response = await apiClient.get(`/activos-fijos/${activoId}/qr-code/`, {
        responseType: 'blob'
    });
    return response.data;
};