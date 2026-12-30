import apiClient from './client';

export async function fetchUploadConfig() {
  const { data } = await apiClient.get('/uploads/config');
  return data;
}

export async function uploadRoadImage(file, source = 'upload', onUploadProgress) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('source', source);

  const { data } = await apiClient.post('/uploads/image', formData, {
    headers: {
      // Let browser/Axios set the multipart boundary automatically
      'Content-Type': 'multipart/form-data',
    },
    timeout: 60000,
    onUploadProgress: (evt) => {
      if (onUploadProgress && evt.total) {
        onUploadProgress(Math.round((evt.loaded / evt.total) * 100));
      }
    },
  });
  return data;
}

export function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
