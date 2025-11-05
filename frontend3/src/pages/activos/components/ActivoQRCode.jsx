import React, { useState, useEffect } from 'react';
import { QrCode, Download } from 'lucide-react';
import { getQRCode } from '../../../api/revalorizacionService';

const ActivoQRCode = ({ activoId }) => {
    const [qrUrl, setQrUrl] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchQR = async () => {
            try {
                setLoading(true);
                const blob = await getQRCode(activoId);
                const url = URL.createObjectURL(blob);
                setQrUrl(url);
            } catch (error) {
                console.error('Error al cargar el código QR:', error);
            } finally {
                setLoading(false);
            }
        };

        if (activoId) {
            fetchQR();
        }

        return () => {
            if (qrUrl) {
                URL.revokeObjectURL(qrUrl);
            }
        };
    }, [activoId]);

    const handleDownload = () => {
        if (!qrUrl) return;
        
        const link = document.createElement('a');
        link.href = qrUrl;
        link.download = `activo-${activoId}-qr.png`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center p-4">
                <QrCode className="animate-pulse text-gray-400" />
            </div>
        );
    }

    if (!qrUrl) {
        return (
            <div className="text-center p-4 text-gray-500">
                QR no disponible
            </div>
        );
    }

    return (
        <div className="space-y-4">
            <div className="flex justify-center">
                <img src={qrUrl} alt="Código QR del activo" className="w-48 h-48" />
            </div>
            <button
                onClick={handleDownload}
                className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-accent text-white rounded-lg hover:bg-opacity-90 transition-colors"
            >
                <Download size={18} />
                Descargar QR
            </button>
        </div>
    );
};

export default ActivoQRCode;