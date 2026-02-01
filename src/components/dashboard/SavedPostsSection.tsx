import { Trash2, ExternalLink, Twitter, Linkedin, Globe } from "lucide-react";
import type { SavedPost } from "@/lib/api";

interface SavedPostsSectionProps {
  posts: SavedPost[];
  onDelete: (id: string) => void;
}

function platformIcon(platform: string | null) {
  switch (platform?.toLowerCase()) {
    case "twitter":
    case "x":
      return <Twitter className="w-4 h-4" />;
    case "linkedin":
      return <Linkedin className="w-4 h-4" />;
    default:
      return <Globe className="w-4 h-4" />;
  }
}

const SavedPostsSection = ({
  posts,
  onDelete,
}: SavedPostsSectionProps) => {
  if (posts.length === 0) {
    return (
      <div className="bg-white rounded-2xl border border-[#E7E5E4] p-8 text-center">
        <p className="text-[#78716C]">
          No saved posts yet. Use the Rex extension to save posts from Twitter or LinkedIn.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-2">
          <h2 className="text-xl font-bold text-[#1C1917]">
            Saved Posts
          </h2>
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#FE5C02] text-white">
            {posts.length}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {posts.map((post) => (
            <div
              key={post.id}
              className="relative rounded-xl border border-[#E7E5E4] bg-white p-4 shadow-sm hover:shadow-elegant hover:border-[#FE5C02]/40 transition-all"
            >
              {/* Platform + Author */}
              <div className="flex items-center gap-2 mb-2">
                <div className="w-7 h-7 rounded-full bg-[#FFF3ED] text-[#FE5C02] flex items-center justify-center">
                  {platformIcon(post.platform)}
                </div>
                {post.author_name && (
                  <span className="text-sm font-medium truncate">
                    {post.author_name}
                  </span>
                )}
                {post.author_handle && (
                  <span className="text-xs text-[#A8A29E] truncate">
                    @{post.author_handle}
                  </span>
                )}
              </div>

              {/* Content preview */}
              <p className="text-sm text-[#1C1917] line-clamp-3">
                {post.content}
              </p>

              {/* Footer */}
              <div className="flex items-center justify-between mt-3">
                <span className="text-xs text-[#A8A29E]">
                  {new Date(post.saved_at).toLocaleDateString()}
                </span>
                <div className="flex items-center gap-2">
                  {post.original_url && (
                    <a
                      href={post.original_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={(e) => e.stopPropagation()}
                      className="text-[#78716C] hover:text-[#FE5C02] transition-colors"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(post.id);
                    }}
                    className="text-[#78716C] hover:text-red-500 transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
        ))}
      </div>
    </div>
  );
};

export default SavedPostsSection;
