import { useState, useEffect, useRef } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Loader2, Upload, Link, Plus, X, FileText, Check, AlertCircle } from "lucide-react";
import {
  batchUploadSources,
  addUrlSource,
  getSourcesStatus,
  fetchSavedPosts,
  deleteSavedPost,
  type SourcesStatus,
  type SavedPost,
} from "@/lib/api";
import IntegrationsPanel from "@/components/dashboard/IntegrationsPanel";
import SavedPostsSection from "@/components/dashboard/SavedPostsSection";
import { type Lesson } from "@/lib/store";
import { toast } from "sonner";

interface MemoryViewProps {
  onLessonGenerated?: (lesson: Lesson) => void;
}

const MAX_FILES = 5;

const MemoryView = ({ onLessonGenerated }: MemoryViewProps) => {
  const [savedPosts, setSavedPosts] = useState<SavedPost[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showAddUrl, setShowAddUrl] = useState(false);
  const [urlInput, setUrlInput] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isAddingUrl, setIsAddingUrl] = useState(false);
  
  // File upload state
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  // Processing status
  const [status, setStatus] = useState<SourcesStatus>({ pending: 0, processing: 0, done: 0, error: 0 });

  useEffect(() => {
    const load = async () => {
      setIsLoading(true);
      try {
        const [postsData, statusData] = await Promise.all([
          fetchSavedPosts(),
          getSourcesStatus(),
        ]);
        setSavedPosts(postsData);
        setStatus(statusData);
      } catch (err) {
        console.warn("Failed to load memory:", err);
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  // Poll for status updates when there are pending/processing items
  useEffect(() => {
    if (status.pending > 0 || status.processing > 0) {
      const interval = setInterval(async () => {
        const newStatus = await getSourcesStatus();
        setStatus(newStatus);
      }, 5000);
      return () => clearInterval(interval);
    }
  }, [status.pending, status.processing]);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;

    // Add new files, respecting max limit
    setSelectedFiles((prev) => {
      const combined = [...prev, ...files];
      if (combined.length > MAX_FILES) {
        toast.error(`Maximum ${MAX_FILES} files allowed`);
        return combined.slice(0, MAX_FILES);
      }
      return combined;
    });

    // Reset input so same file can be selected again
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) return;

    setIsUploading(true);
    try {
      const result = await batchUploadSources(selectedFiles);
      toast.success(result.message);
      setSelectedFiles([]);
      // Refresh status
      const newStatus = await getSourcesStatus();
      setStatus(newStatus);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to upload files");
    } finally {
      setIsUploading(false);
    }
  };

  const handleAddUrl = async () => {
    if (!urlInput.trim()) return;

    setIsAddingUrl(true);
    try {
      const result = await addUrlSource(urlInput.trim());
      toast.success(result.message);
      setUrlInput("");
      setShowAddUrl(false);
      // Refresh status
      const newStatus = await getSourcesStatus();
      setStatus(newStatus);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to add URL");
    } finally {
      setIsAddingUrl(false);
    }
  };

  const handleDeletePost = async (id: string) => {
    try {
      await deleteSavedPost(id);
      setSavedPosts((prev) => prev.filter((p) => p.id !== id));
    } catch {
      toast.error("Failed to delete post");
    }
  };

  const totalProcessed = status.done + status.error;
  const hasProcessing = status.pending > 0 || status.processing > 0;

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-[#1C1917]">Memory</h1>
        <p className="text-[#78716C] mt-1">
          Upload documents and manage your knowledge base
        </p>
      </div>

      {/* Document Upload */}
      <div className="bg-white rounded-xl border border-[#E7E5E4] p-6">
        <h2 className="text-lg font-semibold text-[#1C1917] mb-2">Upload Documents</h2>
        <p className="text-sm text-gray-500 mb-4">
          Upload up to {MAX_FILES} documents at once. They will be processed and added to your knowledge base.
        </p>

        {/* File selection area */}
        <div className="border-2 border-dashed border-gray-200 rounded-lg p-4 mb-4">
          <input
            ref={fileInputRef}
            type="file"
            className="hidden"
            onChange={handleFileSelect}
            accept=".pdf,.doc,.docx,.txt,.png,.jpg,.jpeg,.webp"
            multiple
            disabled={isUploading || selectedFiles.length >= MAX_FILES}
          />
          
          {selectedFiles.length === 0 ? (
            <div className="text-center py-4">
              <Upload className="w-8 h-8 mx-auto text-gray-400 mb-2" />
              <p className="text-sm text-gray-500 mb-2">
                Drag files here or click to select
              </p>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => fileInputRef.current?.click()}
                disabled={isUploading}
              >
                Select Files
              </Button>
            </div>
          ) : (
            <div className="space-y-2">
              {selectedFiles.map((file, index) => (
                <div
                  key={`${file.name}-${index}`}
                  className="flex items-center justify-between bg-gray-50 rounded-md px-3 py-2"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <FileText className="w-4 h-4 text-gray-500 flex-shrink-0" />
                    <span className="text-sm truncate">{file.name}</span>
                    <span className="text-xs text-gray-400">
                      ({(file.size / 1024).toFixed(1)} KB)
                    </span>
                  </div>
                  <button
                    onClick={() => removeFile(index)}
                    className="text-gray-400 hover:text-red-500 flex-shrink-0"
                    disabled={isUploading}
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              ))}
              
              {selectedFiles.length < MAX_FILES && (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="w-full"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isUploading}
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Add more files ({MAX_FILES - selectedFiles.length} remaining)
                </Button>
              )}
            </div>
          )}
        </div>

        {/* Upload button */}
        {selectedFiles.length > 0 && (
          <Button
            onClick={handleUpload}
            disabled={isUploading}
            className="w-full mb-4"
          >
            {isUploading ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Uploading {selectedFiles.length} file(s)...
              </>
            ) : (
              <>
                <Upload className="w-4 h-4 mr-2" />
                Upload {selectedFiles.length} file(s)
              </>
            )}
          </Button>
        )}

        {/* Add URL section */}
        <div className="border-t pt-4">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setShowAddUrl(!showAddUrl)}
            disabled={isAddingUrl}
          >
            <Link className="w-3 h-3 mr-2" />
            Add URL
          </Button>

          {showAddUrl && (
            <div className="flex gap-2 mt-3">
              <Input
                type="url"
                placeholder="https://..."
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                disabled={isAddingUrl}
                className="flex-1"
              />
              <Button
                size="sm"
                onClick={handleAddUrl}
                disabled={isAddingUrl || !urlInput.trim()}
              >
                {isAddingUrl ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Plus className="w-4 h-4" />
                )}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setShowAddUrl(false);
                  setUrlInput("");
                }}
              >
                <X className="w-4 h-4" />
              </Button>
            </div>
          )}
        </div>

        {/* Processing status */}
        {(hasProcessing || totalProcessed > 0) && (
          <div className="border-t pt-4 mt-4">
            <h3 className="text-sm font-medium text-gray-700 mb-2">Processing Status</h3>
            <div className="flex gap-4 text-sm">
              {status.pending > 0 && (
                <div className="flex items-center gap-1 text-yellow-600">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  {status.pending} pending
                </div>
              )}
              {status.processing > 0 && (
                <div className="flex items-center gap-1 text-blue-600">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  {status.processing} processing
                </div>
              )}
              {status.done > 0 && (
                <div className="flex items-center gap-1 text-green-600">
                  <Check className="w-3 h-3" />
                  {status.done} processed
                </div>
              )}
              {status.error > 0 && (
                <div className="flex items-center gap-1 text-red-600">
                  <AlertCircle className="w-3 h-3" />
                  {status.error} errors
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Integrations */}
      <IntegrationsPanel />

      {/* Saved Posts */}
      <SavedPostsSection
        posts={savedPosts}
        onDelete={handleDeletePost}
      />
    </div>
  );
};

export default MemoryView;
