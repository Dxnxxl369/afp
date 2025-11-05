import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';
import Modal from '../components/Modal';
import { usePermissions } from '../hooks/usePermissions';
import { api } from '../services/api';
import RevalorizacionHistorial from './revalorizacion/components/RevalorizacionHistorial';

const RevalorizacionPage = () => {
    const [activos, setActivos] = useState([]);
    const [selectedActivo, setSelectedActivo] = useState(null);
    const [loading, setLoading] = useState(false);
    const [showModal, setShowModal] = useState(false);
    const [revalorizaciones, setRevalorizaciones] = useState([]);
    const [formData, setFormData] = useState({
        tipo: 'factor',
        valor: '',
        notas: ''
    });
    const { hasPermission } = usePermissions();
    const navigate = useNavigate();

    // Verificar permisos al montar
    useEffect(() => {
        if (!hasPermission('add_revalorizacionactivo')) {
            navigate('/app/dashboard');
            toast.error('No tienes permiso para acceder a esta página');
        }
    }, [hasPermission, navigate]);

    // Cargar activos al montar
    useEffect(() => {
        loadActivos();
        if (selectedActivo) {
            loadRevalorizaciones(selectedActivo.id);
        }
    }, [selectedActivo]);

    const loadActivos = async () => {
        try {
            setLoading(true);
            const response = await api.get('/activos-fijos/');
            setActivos(response.data);
        } catch (error) {
            console.error('Error al cargar activos:', error);
            toast.error('Error al cargar la lista de activos');
        } finally {
            setLoading(false);
        }
    };

    const loadRevalorizaciones = async (activoId) => {
        try {
            const response = await api.get(`/revalorizaciones/?activo=${activoId}`);
            setRevalorizaciones(response.data);
        } catch (error) {
            console.error('Error al cargar revalorizaciones:', error);
            toast.error('Error al cargar el historial de revalorizaciones');
        }
    };

    const handleActivoClick = (activo) => {
        setSelectedActivo(activo);
        setShowModal(true);
        // Reset form
        setFormData({
            tipo: 'factor',
            valor: '',
            notas: ''
        });
    };

    const handleInputChange = (e) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        
        if (!formData.valor) {
            toast.warn('Por favor ingresa un valor para la revalorización');
            return;
        }

        try {
            setLoading(true);
            await api.post('/revalorizaciones/', {
                activo: selectedActivo.id,
                tipo: formData.tipo,
                valor: formData.valor,
                notas: formData.notas || ''
            });

            toast.success('Revalorización realizada con éxito');
            setShowModal(false);
            loadActivos();
            if (selectedActivo) {
                loadRevalorizaciones(selectedActivo.id);
            }
        } catch (error) {
            console.error('Error al revalorizar:', error);
            toast.error(error.response?.data?.detail || 'Error al realizar la revalorización');
        } finally {
            setLoading(false);
        }
    };

    if (!hasPermission('add_revalorizacionactivo')) {
        return null;
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <h1 className="text-2xl font-bold mb-6">Revalorización de Activos</h1>
            
            {loading ? (
                <div className="text-center">
                    <p>Cargando...</p>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {activos.map((activo) => (
                        <div
                            key={activo.id}
                            onClick={() => handleActivoClick(activo)}
                            className="p-4 border rounded-lg shadow-sm hover:shadow-md cursor-pointer transition-shadow duration-200 bg-white dark:bg-gray-800"
                        >
                            <h3 className="font-semibold mb-2">{activo.nombre}</h3>
                            <p className="text-gray-600 dark:text-gray-400">Valor actual: ${activo.valor_actual?.toLocaleString('es-MX', { minimumFractionDigits: 2 })}</p>
                            <p className="text-sm text-gray-500 dark:text-gray-500">Código: {activo.codigo}</p>
                        </div>
                    ))}
                </div>
            )}

            {showModal && (
                <Modal
                    isOpen={showModal}
                    onClose={() => setShowModal(false)}
                    title={`Revalorizar Activo: ${selectedActivo?.nombre}`}
                >
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium mb-1">
                                Tipo de Revalorización
                            </label>
                            <select
                                name="tipo"
                                value={formData.tipo}
                                onChange={handleInputChange}
                                className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500 focus:border-transparent"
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
                                onChange={handleInputChange}
                                className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium mb-1">
                                Notas (opcional)
                            </label>
                            <textarea
                                name="notas"
                                value={formData.notas}
                                onChange={handleInputChange}
                                className="w-full p-2 border rounded focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                rows="3"
                            />
                        </div>

                        <div className="border-t pt-4 mt-4">
                            <button
                                type="submit"
                                disabled={loading}
                                className="w-full px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-blue-300"
                            >
                                {loading ? 'Procesando...' : 'Revalorizar Activo'}
                            </button>
                        </div>
                    </form>

                    <div className="mt-6">
                        <h3 className="text-lg font-semibold mb-4">Historial de Revalorizaciones</h3>
                        <RevalorizacionHistorial revalorizaciones={revalorizaciones} />
                    </div>
                </Modal>
            )}
        </div>
    );
};

export default RevalorizacionPage;