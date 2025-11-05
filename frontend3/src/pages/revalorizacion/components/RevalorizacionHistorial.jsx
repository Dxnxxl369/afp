import React, { useState, useEffect } from 'react';
import format from 'date-fns/format';
import es from 'date-fns/locale/es';
import { Loader } from 'lucide-react';
import { usePermissions } from '../../../hooks/usePermissions';
import { getRevalorizaciones } from '../../../api/revalorizacionService';

const RevalorizacionHistorial = ({ activoId }) => {
    const [revalorizaciones, setRevalorizaciones] = useState([]);
    const [loading, setLoading] = useState(true);
    const { hasPermission } = usePermissions();
    const canView = hasPermission('view_revalorizacion');

    useEffect(() => {
        const fetchRevalorizaciones = async () => {
            if (!canView || !activoId) return;
            try {
                setLoading(true);
                const data = await getRevalorizaciones(activoId);
                setRevalorizaciones(data.results || data || []);
            } catch (error) {
                console.error('Error al cargar revalorizaciones:', error);
            } finally {
                setLoading(false);
            }
        };
        fetchRevalorizaciones();
    }, [activoId, canView]);

    if (!canView) {
        return <div className="text-center p-4 text-gray-500">No tienes permisos para ver el historial</div>;
    }

    if (loading) {
        return (
            <div className="flex justify-center items-center p-4">
                <Loader className="animate-spin text-accent" />
            </div>
        );
    }

    if (!revalorizaciones?.length) {
        return (
            <div className="text-center p-4 text-gray-500">
                No hay historial de revalorizaciones
            </div>
        );
    }

    return (
        <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
                <thead className="bg-gray-50 dark:bg-gray-800">
                    <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Fecha
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Tipo
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Valor Anterior
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Valor Nuevo
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Realizado Por
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                            Notas
                        </th>
                    </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200 dark:bg-gray-900 dark:divide-gray-700">
                    {revalorizaciones.map((rev) => (
                        <tr key={rev.id} className="hover:bg-gray-50 dark:hover:bg-gray-800">
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-300">
                                {format(new Date(rev.timestamp), "d 'de' MMMM, yyyy HH:mm", { locale: es })}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-300">
                                {rev.tipo === 'factor' ? 'Factor' :
                                 rev.tipo === 'porcentual' ? 'Porcentual' : 'Valor Fijo'}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-300">
                                ${rev.valor_anterior?.toLocaleString('es-MX', { minimumFractionDigits: 2 })}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-300">
                                ${rev.valor_nuevo?.toLocaleString('es-MX', { minimumFractionDigits: 2 })}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-gray-300">
                                {rev.realizado_por?.first_name} {rev.realizado_por?.last_name}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-900 dark:text-gray-300">
                                {rev.notas || '-'}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

export default RevalorizacionHistorial;