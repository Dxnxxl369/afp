import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { ArrowUpDown, Plus, FilePlus2, Loader } from 'lucide-react';
import { getActivosFijos } from '../../../api/dataService';
import { createRevalorizacion } from '../../../api/revalorizacionService';
import Modal from '../../../components/Modal';
import { useNotification } from '../../../context/NotificacionContext';
import { usePermissions } from '../../../hooks/usePermissions';
import RevalorizacionHistorial from './RevalorizacionHistorial';

const RevalorizacionForm = ({ activo, onSave, onCancel }) => {
    const [formData, setFormData] = useState({
        tipo: 'factor',
        valor: '',
        notas: ''
    });

    const handleSubmit = (e) => {
        e.preventDefault();
        onSave({
            activo: activo.id,
            ...formData
        });
    };

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-4">
            <div>
                <label className="block text-sm font-medium mb-1">Tipo de Revalorización</label>
                <select
                    name="tipo"
                    value={formData.tipo}
                    onChange={handleChange}
                    className="w-full p-3 bg-tertiary rounded-lg text-primary focus:outline-none focus:ring-2 focus:ring-accent"
                >
                    <option value="factor">Factor (multiplicador)</option>
                    <option value="porcentual">Porcentual (%)</option>
                    <option value="valor_fijo">Valor Fijo ($)</option>
                </select>
            </div>

            <div>
                <label className="block text-sm font-medium mb-1">
                    {formData.tipo === 'factor' ? 'Factor (ej: 1.1 para aumentar 10%)' :
                     formData.tipo === 'porcentual' ? 'Porcentaje (ej: 10 para aumentar 10%)' :
                     'Nuevo valor ($)'}
                </label>
                <input
                    type="number"
                    name="valor"
                    step="0.01"
                    value={formData.valor}
                    onChange={handleChange}
                    className="w-full p-3 bg-tertiary rounded-lg text-primary focus:outline-none focus:ring-2 focus:ring-accent"
                    required
                />
            </div>

            <div>
                <label className="block text-sm font-medium mb-1">Notas (opcional)</label>
                <textarea
                    name="notas"
                    value={formData.notas}
                    onChange={handleChange}
                    rows="3"
                    className="w-full p-3 bg-tertiary rounded-lg text-primary focus:outline-none focus:ring-2 focus:ring-accent"
                />
            </div>

            <div className="flex justify-end gap-3 pt-2">
                <button 
                    type="button" 
                    onClick={onCancel} 
                    className="px-4 py-2 rounded-lg text-primary hover:bg-tertiary"
                >
                    Cancelar
                </button>
                <button 
                    type="submit" 
                    className="px-4 py-2 bg-accent text-white font-semibold rounded-lg hover:bg-opacity-90"
                >
                    Guardar
                </button>
            </div>
        </form>
    );
};

export default function RevalorizacionList() {
    const [activos, setActivos] = useState([]);
    const [loading, setLoading] = useState(true);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [selectedActivo, setSelectedActivo] = useState(null);
    const { showNotification } = useNotification();
    const { hasPermission } = usePermissions();
    
    const canView = hasPermission('view_revalorizacion');
    const canManage = hasPermission('manage_revalorizacion');

    const fetchActivos = async () => {
        try {
            setLoading(true);
            const data = await getActivosFijos();
            setActivos(data.results || data || []);
        } catch (error) {
            console.error("Error al obtener activos:", error);
            showNotification('Error al cargar los activos', 'error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (canView) {
            fetchActivos();
        }
    }, [canView]);

    const handleActivoClick = (activo) => {
        if (!canManage) {
            showNotification('No tienes permisos para revalorizar activos', 'error');
            return;
        }
        setSelectedActivo(activo);
        setIsModalOpen(true);
    };

    const handleSave = async (data) => {
        try {
            await createRevalorizacion(data);
            showNotification('Revalorización realizada con éxito');
            setIsModalOpen(false);
            fetchActivos();
        } catch (error) {
            console.error("Error al revalorizar:", error);
            showNotification('Error al realizar la revalorización', 'error');
        }
    };

    if (!canView) {
        return (
            <div className="text-center p-8">
                <p className="text-gray-500">No tienes permisos para ver las revalorizaciones</p>
            </div>
        );
    }

    return (
        <>
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
            >
                <div className="mb-8">
                    <h1 className="text-4xl font-bold text-primary mb-2">Revalorización de Activos</h1>
                    <p className="text-secondary">Gestiona la revalorización de los activos fijos.</p>
                </div>

                <div className="bg-secondary border border-theme rounded-xl p-4">
                    {loading ? (
                        <div className="flex justify-center items-center h-48">
                            <Loader className="animate-spin text-accent" />
                        </div>
                    ) : activos.length === 0 ? (
                        <p className="text-center text-tertiary py-12">No hay activos para mostrar.</p>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                            {activos.map((activo) => (
                                <motion.div
                                    key={activo.id}
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="p-4 border border-theme rounded-lg hover:shadow-md cursor-pointer transition-shadow duration-200 bg-white dark:bg-gray-800"
                                    onClick={() => handleActivoClick(activo)}
                                >
                                    <div className="flex items-center justify-between mb-2">
                                        <h3 className="font-semibold text-primary">{activo.nombre}</h3>
                                        <div className="p-2 bg-accent bg-opacity-10 rounded-lg">
                                            <ArrowUpDown className="text-accent" size={18} />
                                        </div>
                                    </div>
                                    <p className="text-sm text-secondary mb-1">Código: {activo.codigo_interno}</p>
                                    <p className="text-lg font-medium text-primary">${activo.valor_actual?.toLocaleString('es-MX', { minimumFractionDigits: 2 })}</p>
                                </motion.div>
                            ))}
                        </div>
                    )}
                </div>
            </motion.div>

            <Modal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                title={`Revalorizar Activo: ${selectedActivo?.nombre}`}
            >
                <div className="space-y-6">
                    <RevalorizacionForm
                        activo={selectedActivo}
                        onSave={handleSave}
                        onCancel={() => setIsModalOpen(false)}
                    />
                    {selectedActivo && (
                        <div className="mt-8">
                            <h3 className="text-lg font-semibold mb-4">Historial de Revalorizaciones</h3>
                            <RevalorizacionHistorial activoId={selectedActivo.id} />
                        </div>
                    )}
                </div>
            </Modal>
        </>
    );
}