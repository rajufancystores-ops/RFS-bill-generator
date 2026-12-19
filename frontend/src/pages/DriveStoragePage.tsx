import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  CheckCircle2,
  Cloud,
  CloudOff,
  Download,
  ExternalLink,
  FolderOpen,
  RefreshCw,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { driveApi } from '../services/api';
import type { DriveFileEntry, DriveStatus } from '../types';
import { triggerBlobDownload } from '../utils/format';

export function DriveStoragePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { refreshUser } = useAuth();

  const [status, setStatus] = useState<DriveStatus | null>(null);
  const [files, setFiles] = useState<DriveFileEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const initializedRef = useRef(false);

  const loadDrive = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const st = await driveApi.status();
      setStatus(st);
      if (st.connected) {
        const res = await driveApi.listFiles();
        setFiles(res.files);
      } else {
        setFiles([]);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to check Google Drive status');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (initializedRef.current) return;
    initializedRef.current = true;

    const connectedParam = searchParams.get('connected');
    const errorParam = searchParams.get('error');
    if (connectedParam === '1') {
      setNotice('Google Drive connected! New and updated bills will now sync automatically.');
      setSearchParams({}, { replace: true });
      refreshUser();
    } else if (errorParam) {
      setError(`Google Drive connection error: ${errorParam}`);
      setSearchParams({}, { replace: true });
    }
    loadDrive();
  }, [loadDrive, searchParams, setSearchParams, refreshUser]);

  const handleConnect = async () => {
    setBusy(true);
    setError(null);
    try {
      const authUrl = await driveApi.getAuthUrl();
      window.location.href = authUrl;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Unable to start Google Drive OAuth flow');
      setBusy(false);
    }
  };

  const handleDisconnect = async () => {
    setBusy(true);
    setError(null);
    try {
      await driveApi.disconnect();
      await refreshUser();
      setNotice('Google Drive disconnected.');
      await loadDrive();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to disconnect Google Drive');
    } finally {
      setBusy(false);
    }
  };

  const handleDownload = async (file: DriveFileEntry) => {
    setDownloadingId(file.id);
    try {
      const blob = await driveApi.downloadFile(file.id);
      triggerBlobDownload(blob, file.name);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to download file from Google Drive');
    } finally {
      setDownloadingId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-[#6B5F49]">
        Loading Google Drive cloud storage...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serifDisplay text-2xl font-bold text-[#1D1D1D]">
          Google Drive Cloud Storage
        </h1>
        <p className="text-sm text-[#6B5F49]">
          Connect your Google Drive so every saved invoice is backed up automatically in{' '}
          <span className="font-semibold text-[#1D1D1D]">RFS Invoices/Year/Month</span> folders and available to download here anytime.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Connection Status Card */}
      <div className="rfs-card flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div className="flex items-center gap-4">
          <div
            className={`flex h-14 w-14 items-center justify-center rounded-2xl ${
              status?.connected
                ? 'bg-emerald-100 text-emerald-700'
                : 'bg-[#F9F1DF] text-[#9D7824]'
            }`}
          >
            {status?.connected ? <Cloud className="h-7 w-7" /> : <CloudOff className="h-7 w-7" />}
          </div>
          <div>
            <div className="font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              {status?.connected ? 'Google Drive Connected' : 'Google Drive Not Connected'}
            </div>
            <div className="mt-0.5 text-sm text-[#6B5F49]">
              {status?.connected ? (
                <>
                  Account: <span className="font-semibold text-[#1D1D1D]">{status.email}</span> • Folder:{' '}
                  <span className="font-semibold text-[#1D1D1D]">{status.folder_name}</span>
                </>
              ) : status?.configured ? (
                'Click Connect Google Drive to authorize saving bills to your Drive.'
              ) : (
                'Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in backend environment variables to enable Google Drive OAuth.'
              )}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {status?.connected ? (
            <>
              <button type="button" onClick={loadDrive} className="rfs-btn-outline">
                <RefreshCw className="h-4 w-4" />
                Refresh Files
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={handleDisconnect}
                className="rounded-xl border border-red-200 bg-white px-4 py-2.5 text-sm font-semibold text-red-700 hover:bg-red-50"
              >
                Disconnect
              </button>
            </>
          ) : (
            <button
              type="button"
              disabled={busy || !status?.configured}
              onClick={handleConnect}
              className="rfs-btn-gold"
            >
              <Cloud className="h-4 w-4" />
              {busy ? 'Redirecting...' : 'Connect Google Drive'}
            </button>
          )}
        </div>
      </div>

      {/* Drive Files Table */}
      {status?.connected && (
        <div className="rfs-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#DFD2B8] px-5 py-4">
            <h2 className="flex items-center gap-2 font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              <FolderOpen className="h-5 w-5 text-[#C99E38]" />
              Saved Bills in Google Drive ({files.length})
            </h2>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F9F1DF] text-xs uppercase text-[#6B5F49]">
                <tr>
                  <th className="px-4 py-3">File Name</th>
                  <th className="px-4 py-3">Last Updated</th>
                  <th className="px-4 py-3 text-right">Size</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECE0C8]">
                {files.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-[#6B5F49]">
                      No bills uploaded yet. Save an invoice or click &ldquo;Save to Google Drive&rdquo; from Invoice History.
                    </td>
                  </tr>
                ) : (
                  files.map((file) => (
                    <tr key={file.id} className="hover:bg-[#F9F1DF]/45">
                      <td className="px-4 py-3 font-semibold text-[#1D1D1D]">{file.name}</td>
                      <td className="px-4 py-3 text-[#52493A]">
                        {file.modified_time
                          ? new Date(file.modified_time).toLocaleString('en-IN')
                          : '—'}
                      </td>
                      <td className="px-4 py-3 text-right text-[#52493A]">
                        {file.size ? `${Math.round(file.size / 1024)} KB` : '—'}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex gap-2">
                          <button
                            type="button"
                            disabled={downloadingId === file.id}
                            onClick={() => handleDownload(file)}
                            className="rfs-btn-outline !px-3 !py-1.5 !text-xs"
                          >
                            <Download className="h-3.5 w-3.5" />
                            {downloadingId === file.id ? 'Downloading...' : 'Download'}
                          </button>
                          {file.web_view_link && (
                            <a
                              href={file.web_view_link}
                              target="_blank"
                              rel="noreferrer"
                              className="rfs-btn-outline !px-3 !py-1.5 !text-xs"
                            >
                              <ExternalLink className="h-3.5 w-3.5" />
                              Open
                            </a>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
