# Homebrew formula template. The release script fills in the sha256 values from SHA256SUMS.txt.
# Publish in a tap repository (e.g. bloodmcp/homebrew-tap) as Formula/bloodmcp.rb.
class Bloodmcp < Formula
  desc "The six official MCP reference servers in one tiny native binary"
  homepage "https://github.com/ahmed-dev25/bloodmcp"
  version "0.1.0"
  license "MIT"

  on_macos do
    on_arm do
      url "https://github.com/ahmed-dev25/bloodmcp/releases/download/v#{version}/bloodmcp-macos-arm64.tar.gz"
      sha256 "REPLACE_WITH_MACOS_ARM64_SHA256"
    end
  end

  on_linux do
    on_intel do
      url "https://github.com/ahmed-dev25/bloodmcp/releases/download/v#{version}/bloodmcp-linux-x86_64.tar.gz"
      sha256 "REPLACE_WITH_LINUX_X86_64_SHA256"
    end
    on_arm do
      url "https://github.com/ahmed-dev25/bloodmcp/releases/download/v#{version}/bloodmcp-linux-arm64.tar.gz"
      sha256 "REPLACE_WITH_LINUX_ARM64_SHA256"
    end
  end

  def install
    bin.install "bloodmcp", "bloodmcp-fetch"
    doc.install "LICENSE", "NOTICE", "README.md"
  end

  test do
    assert_match "usage:", shell_output("#{bin}/bloodmcp 2>&1", 1)
  end
end
