import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

export const getHealth = async () => {
  const res = await api.get('/health');
  return res.data;
};

export const reloadModel = async () => {
  const res = await api.post('/reload-model');
  return res.data;
};

export const getAnalyticsSummary = async () => {
  const res = await api.get('/analytics/summary');
  return res.data;
};

export const getModelMetrics = async () => {
  const res = await api.get('/analytics/model-metrics');
  return res.data;
};

export const getHistory = async (params = {}) => {
  const res = await api.get('/history', { params });
  return res.data;
};

export const getHistoryDetail = async (id) => {
  const res = await api.get(`/history/${id}`);
  return res.data;
};

export const deleteHistoryRecord = async (id) => {
  const res = await api.delete(`/history/${id}`);
  return res.data;
};

export const purgeAllHistory = async () => {
  const res = await api.delete('/history');
  return res.data;
};

export const inspectWeldImage = async (file, notes = '', qualityLevel = 'B') => {
  const formData = new FormData();
  formData.append('file', file);
  if (notes) formData.append('notes', notes);
  formData.append('quality_level', qualityLevel);

  const res = await api.post('/inspect/image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
};

export const inspectLiveFrame = async (frameBase64, sourceId = 'webcam', qualityLevel = 'B') => {
  const res = await api.post('/inspect/frame', {
    frame_data: frameBase64,
    source_id: sourceId,
    quality_level: qualityLevel
  });
  return res.data;
};

export const getSimulationSample = async (defectPreference = 'random') => {
  const res = await api.get('/simulation/sample', {
    params: { defect_preference: defectPreference },
  });
  return res.data;
};

export const getSimulationStats = async () => {
  const res = await api.get('/simulation/stats');
  return res.data;
};

export const resetSimulation = async () => {
  const res = await api.post('/simulation/reset');
  return res.data;
};

export const getPdfReportUrl = (inspectionId) => {
  return `/api/report/pdf/${inspectionId}`;
};

export const getExportCsvUrl = () => {
  return `/api/history/export/csv`;
};
