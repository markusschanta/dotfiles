# Make the ~/Library folder visible
chflags nohidden ~/Library/

# Import terminal profile
open macos/markus.terminal

# Keep the order of Spaces fixed (don't rearrange based on most recent use)
defaults write com.apple.dock mru-spaces -bool false
killall Dock
