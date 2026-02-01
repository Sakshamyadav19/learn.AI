import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Cloud, HardDrive, Check, X, Loader2, ExternalLink } from "lucide-react";
import {
  getIntegrations,
  connectNotion,
  disconnectNotion,
  connectDrive,
  disconnectDrive,
  type IntegrationsStatus,
} from "@/lib/api";
import { toast } from "sonner";

const IntegrationsPanel = () => {
  const [integrations, setIntegrations] = useState<IntegrationsStatus>({
    notion: false,
    google_drive: false,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isConnectingNotion, setIsConnectingNotion] = useState(false);
  const [isConnectingDrive, setIsConnectingDrive] = useState(false);

  const loadIntegrations = async () => {
    try {
      const data = await getIntegrations();
      setIntegrations(data);
    } catch (err) {
      console.warn("Failed to load integrations:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadIntegrations();

    // Listen for OAuth popup completion
    const handleMessage = (event: MessageEvent) => {
      if (event.data?.type === "oauth_complete") {
        loadIntegrations();
        toast.success(`${event.data.provider} connected successfully`);
      }
    };
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, []);

  const handleConnectNotion = async () => {
    setIsConnectingNotion(true);
    try {
      const authUrl = await connectNotion();
      if (authUrl) {
        // Open OAuth in popup
        const popup = window.open(authUrl, "notion_auth", "width=600,height=700");
        
        // Poll for popup closure and reload integrations
        const pollTimer = setInterval(() => {
          if (popup?.closed) {
            clearInterval(pollTimer);
            loadIntegrations();
            setIsConnectingNotion(false);
          }
        }, 500);
      } else {
        toast.error("Notion OAuth not configured");
        setIsConnectingNotion(false);
      }
    } catch (err) {
      toast.error("Failed to start Notion connection");
      setIsConnectingNotion(false);
    }
  };

  const handleDisconnectNotion = async () => {
    const success = await disconnectNotion();
    if (success) {
      setIntegrations((prev) => ({ ...prev, notion: false }));
      toast.success("Notion disconnected");
    } else {
      toast.error("Failed to disconnect Notion");
    }
  };

  const handleConnectDrive = async () => {
    setIsConnectingDrive(true);
    try {
      const authUrl = await connectDrive();
      if (authUrl) {
        const popup = window.open(authUrl, "drive_auth", "width=600,height=700");
        
        const pollTimer = setInterval(() => {
          if (popup?.closed) {
            clearInterval(pollTimer);
            loadIntegrations();
            setIsConnectingDrive(false);
          }
        }, 500);
      } else {
        toast.error("Google Drive OAuth not configured");
        setIsConnectingDrive(false);
      }
    } catch (err) {
      toast.error("Failed to start Google Drive connection");
      setIsConnectingDrive(false);
    }
  };

  const handleDisconnectDrive = async () => {
    const success = await disconnectDrive();
    if (success) {
      setIntegrations((prev) => ({ ...prev, google_drive: false }));
      toast.success("Google Drive disconnected");
    } else {
      toast.error("Failed to disconnect Google Drive");
    }
  };

  if (isLoading) {
    return (
      <div className="bg-white rounded-xl border border-[#E7E5E4] p-6">
        <div className="flex items-center gap-2 text-gray-500">
          <Loader2 className="w-4 h-4 animate-spin" />
          Loading integrations...
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl border border-[#E7E5E4] p-6">
      <h2 className="text-lg font-semibold text-[#1C1917] mb-4">Integrations</h2>
      <p className="text-sm text-gray-500 mb-6">
        Connect your accounts to include content from Notion and Google Drive in your lessons.
      </p>

      <div className="space-y-4">
        {/* Notion */}
        <div className="flex items-center justify-between p-4 rounded-lg bg-gray-50 border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-white border border-gray-200 flex items-center justify-center">
              <Cloud className="w-5 h-5 text-gray-700" />
            </div>
            <div>
              <h3 className="font-medium text-gray-900">Notion</h3>
              <p className="text-sm text-gray-500">
                {integrations.notion ? "Connected" : "Not connected"}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {integrations.notion ? (
              <>
                <span className="inline-flex items-center gap-1 text-sm text-green-600">
                  <Check className="w-4 h-4" />
                  Connected
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleDisconnectNotion}
                  className="text-gray-500 hover:text-red-500"
                >
                  <X className="w-4 h-4" />
                </Button>
              </>
            ) : (
              <Button
                size="sm"
                onClick={handleConnectNotion}
                disabled={isConnectingNotion}
                className="bg-[#FE5C02] hover:bg-[#e54d00] text-white"
              >
                {isConnectingNotion ? (
                  <Loader2 className="w-4 h-4 animate-spin mr-1" />
                ) : (
                  <ExternalLink className="w-4 h-4 mr-1" />
                )}
                Connect
              </Button>
            )}
          </div>
        </div>

        {/* Google Drive */}
        <div className="flex items-center justify-between p-4 rounded-lg bg-gray-50 border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-white border border-gray-200 flex items-center justify-center">
              <HardDrive className="w-5 h-5 text-gray-700" />
            </div>
            <div>
              <h3 className="font-medium text-gray-900">Google Drive</h3>
              <p className="text-sm text-gray-500">
                {integrations.google_drive ? "Connected" : "Not connected"}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {integrations.google_drive ? (
              <>
                <span className="inline-flex items-center gap-1 text-sm text-green-600">
                  <Check className="w-4 h-4" />
                  Connected
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleDisconnectDrive}
                  className="text-gray-500 hover:text-red-500"
                >
                  <X className="w-4 h-4" />
                </Button>
              </>
            ) : (
              <Button
                size="sm"
                onClick={handleConnectDrive}
                disabled={isConnectingDrive}
                className="bg-[#FE5C02] hover:bg-[#e54d00] text-white"
              >
                {isConnectingDrive ? (
                  <Loader2 className="w-4 h-4 animate-spin mr-1" />
                ) : (
                  <ExternalLink className="w-4 h-4 mr-1" />
                )}
                Connect
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default IntegrationsPanel;
