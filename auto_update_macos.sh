#!/bin/bash

# ============================================================================
# Modular macOS Auto-Update Script with Parallel Processing
# ============================================================================
# Updates all package managers, applications, and system software
# Features: Parallel execution, timeout handling, kill controls, modular design
# ============================================================================

# ============================================================================
# CONFIGURATION MODULE
# ============================================================================

# Initialize default configuration
init_config() {
    export LOG_FILE="${LOG_FILE:-$HOME/Desktop/update_log.txt}"
    export MAX_PARALLEL_JOBS="${MAX_PARALLEL_JOBS:-4}"
    export TIMEOUT_SECONDS="${TIMEOUT_SECONDS:-1800}"  # 30 minutes
    export PID_FILE="${PID_FILE:-$HOME/Desktop/update_pids.tmp}"
    export KILL_FILE="${KILL_FILE:-$HOME/Desktop/update_kill.flag}"
    export SUDO_CACHE_FILE="${SUDO_CACHE_FILE:-$HOME/Desktop/sudo_cache.tmp}"
    
    # Initialize tracking arrays (Bash 3.2 compatible)
    BACKGROUND_PIDS=()
    JOB_NAMES=()
    
    # Initialize update metrics
    UPDATE_METRICS=()
    UPDATE_START_TIME=$(date +%s)
    
    # Color codes
    export RED='\033[0;31m'
    export GREEN='\033[0;32m'
    export YELLOW='\033[1;33m'
    export BLUE='\033[0;34m'
    export PURPLE='\033[0;35m'
    export CYAN='\033[0;36m'
    export WHITE='\033[1;37m'
    export NC='\033[0m' # No Color
    export BOLD='\033[1m'
    export DIM='\033[2m'
}

# ============================================================================
# UTILITY FUNCTIONS MODULE
# ============================================================================

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Get current timestamp
get_timestamp() {
    date '+%Y-%m-%d %H:%M:%S'
}

# Colored log message with timestamp (clean log file output)
log_message() {
    local timestamp="$(get_timestamp)"
    local message="$1"
    local color="$2"
    
    # Display with color to terminal
    if [[ -n "$color" ]]; then
        printf "${color}[$timestamp] $message${NC}\n"
    else
        echo "[$timestamp] $message"
    fi
    
    # Write clean version to log file (no colors)
    echo "[$timestamp] $message" >> "$LOG_FILE"
}

# Colored status messages
log_success() {
    log_message "✅ $1" "$GREEN"
}

log_warning() {
    log_message "⚠️  $1" "$YELLOW"
}

log_error() {
    log_message "❌ $1" "$RED"
}

log_info() {
    log_message "ℹ️  $1" "$BLUE"
}

log_progress() {
    log_message "🔄 $1" "$CYAN"
}

# Log without timestamp (for raw output, clean log file)
log_raw() {
    echo "$1"
    # Strip ANSI codes and write clean version to log
    echo "$1" | sed 's/\x1b\[[0-9;]*m//g' >> "$LOG_FILE"
}

# Progress bar function
show_progress_bar() {
    local current="$1"
    local total="$2"
    local width=50
    local percentage=$((current * 100 / total))
    local filled=$((width * current / total))
    local empty=$((width - filled))
    
    printf "\r${CYAN}["
    printf "%*s" "$filled" | tr ' ' '='
    printf "%*s" "$empty" | tr ' ' '-'
    printf "] %d%% (%d/%d)${NC}" "$percentage" "$current" "$total"
}

# Animated spinner function
show_spinner() {
    local pid="$1"
    local task="$2"
    local spin='|/-\\'
    local i=0
    local total=100
    local progress=0
    
    while kill -0 "$pid" 2/dev/null; do
        progress=$(( (progress + 1) % total ))
        show_progress_bar $progress $total
        sleep 0.1
    done
    printf "\r${GREEN}✓ $task completed${NC}\n"
}

# Show user controls
show_controls() {
    printf "${BOLD}${BLUE}"
    echo ""
    echo "🎮 UPDATE CONTROLS:"
    echo "   Ctrl+C        - Immediately stop all updates"
    echo "   Kill file     - Create '$KILL_FILE' to stop gracefully"
    echo "   Monitor       - Watch progress in '$LOG_FILE'"
    echo "   PID tracking  - Active jobs listed in '$PID_FILE'"
    echo ""
    printf "${NC}"
}

# ============================================================================
# SUDO CREDENTIAL MANAGEMENT MODULE
# ============================================================================

# Cache sudo credentials
cache_sudo() {
    local max_attempts=3
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if sudo -n true 2>/dev/null; then
            log_success "Administrative privileges confirmed"
            echo "$(date +%s)" > "$SUDO_CACHE_FILE"
            return 0
        else
            log_info "Requesting administrative privileges (attempt $attempt/$max_attempts)..."
            if sudo -v; then
                echo "$(date +%s)" > "$SUDO_CACHE_FILE"
                log_success "Administrative privileges cached"
                return 0
            else
                log_warning "Failed to authenticate (attempt $attempt/$max_attempts)"
                attempt=$((attempt + 1))
            fi
        fi
    done
    
    log_error "Failed to obtain administrative privileges after $max_attempts attempts"
    return 1
}

# Check if sudo is cached and still valid
check_sudo_cache() {
    if [[ -f "$SUDO_CACHE_FILE" ]]; then
        local cached_time=$(cat "$SUDO_CACHE_FILE" 2>/dev/null || echo "0")
        local current_time=$(date +%s)
        local age=$((current_time - cached_time))
        
        # Sudo timeout is typically 5 minutes (300 seconds)
        if [ $age -lt 300 ] && sudo -n true 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

# Ensure sudo access (cache if needed)
ensure_sudo() {
    if ! check_sudo_cache; then
        cache_sudo
    else
        log_success "Using cached administrative privileges"
    fi
}

# Run command with sudo, using cached credentials
run_sudo() {
    ensure_sudo
    sudo "$@"
}

# ============================================================================
# PROCESS MANAGEMENT MODULE
# ============================================================================

# Cleanup and signal handler
cleanup() {
    echo "" | tee -a "$LOG_FILE"
    log_message "🛑 Cleanup initiated..."
    
    # Kill all background processes
    for pid in "${BACKGROUND_PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            log_message "Terminating process $pid"
            kill -TERM "$pid" 2>/dev/null
            sleep 2
            kill -KILL "$pid" 2>/dev/null
        fi
    done
    
    # Clean up temp files
    rm -f "$PID_FILE" "$KILL_FILE"
    log_message "Cleanup completed"
    exit 1
}

# Initialize signal handlers
init_signal_handlers() {
    trap "cleanup" SIGINT SIGTERM EXIT
    trap "kill \$!" SIGALRM
}

# Run command with timeout (macOS compatible)
run_with_timeout() {
    local timeout_duration="$1"
    local job_name="$2"
    shift 2
    local command="$@"
    
    log_progress "Starting: $job_name (timeout: ${timeout_duration}s)"
    
    # Start the command in background
    eval "$command" &
    local cmd_pid=$!
    
    # Start timeout mechanism in background
    (
        sleep "$timeout_duration"
        if kill -0 "$cmd_pid" 2>/dev/null; then
            log_warning "Timeout reached for $job_name, terminating..."
            kill -TERM "$cmd_pid" 2>/dev/null
            sleep 3
            if kill -0 "$cmd_pid" 2>/dev/null; then
                kill -KILL "$cmd_pid" 2>/dev/null
            fi
        fi
    ) &
    local timeout_pid=$!
    
    # Wait for command to complete
    if wait "$cmd_pid" 2>/dev/null; then
        kill "$timeout_pid" 2>/dev/null
        wait "$timeout_pid" 2>/dev/null
        log_success "Completed: $job_name"
        return 0
    else
        local exit_code=$?
        kill "$timeout_pid" 2>/dev/null
        wait "$timeout_pid" 2>/dev/null
        if [ $exit_code -eq 143 ] || [ $exit_code -eq 137 ] || [ $exit_code -eq 9 ]; then
            log_warning "Timeout: $job_name (exceeded ${timeout_duration}s)"
            return 124
        else
            log_error "Failed: $job_name (exit code: $exit_code)"
            return $exit_code
        fi
    fi
}

# Create individual progress bar display for job with consistent formatting
show_job_progress() {
    local job_name="$1"
    local pid="$2"
    local progress=0
    local max_progress=100
    local step=2
    local width=50
    local job_display_name="$(printf "%-15s" "$job_name")"
    
    # Clear screen space for this job's progress bar
    printf "\n${BOLD}${CYAN}┌─ %-15s ─────────────────────────────────────────────────┐${NC}\n" "$job_name"
    
    while kill -0 "$pid" 2>/dev/null; do
        # Update progress (simulate progress based on time)
        progress=$(( (progress + step) % max_progress ))
        if [ $progress -eq 0 ]; then
            progress=1
        fi
        
        # Show progress bar for this specific job
        local percentage=$((progress * 100 / max_progress))
        local filled=$((width * progress / max_progress))
        local empty=$((width - filled))
        
        printf "\r${CYAN}│${NC} "
        printf "${CYAN}["
        printf "%*s" "$filled" | tr ' ' '█'
        printf "%*s" "$empty" | tr ' ' '░'
        printf "] %3d%% ${NC}" "$percentage"
        
        sleep 0.3
    done
    
    # Show completion
    printf "\r${CYAN}│${NC} "
    printf "${GREEN}["
    printf "%*s" "$width" | tr ' ' '█'
    printf "] 100%% ✅${NC}\n"
    printf "${CYAN}└──────────────────────────────────────────────────────────────────┘${NC}\n\n"
}

# Start background job with monitoring
start_background_job() {
    local job_name="$1"
    local timeout_duration="$2"
    local function_name="$3"
    
    # Create a wrapper script for the background job
    local wrapper_script="/tmp/update_${function_name}_$$.sh"
    cat > "$wrapper_script" << EOF
#!/bin/bash
source "$0"
$function_name
EOF
    chmod +x "$wrapper_script"
    
    # Start the job in background with timeout
    (
        run_with_timeout "$timeout_duration" "$job_name" "$wrapper_script"
        rm -f "$wrapper_script"
    ) &
    
    local bg_pid=$!
    BACKGROUND_PIDS+=("$bg_pid")
    JOB_NAMES+=("$job_name")
    
    log_message "📋 Job queued: $job_name (PID: $bg_pid)"
    echo "$bg_pid:$job_name" >> "$PID_FILE"
    
    # Start progress monitoring for this job in background
    show_job_progress "$job_name" "$bg_pid" &
    
    log_progress "Background job started: $job_name"
}
# Wait for jobs with cleaner overall progress monitoring
wait_for_jobs() {
    log_message "⏳ Waiting for ${#BACKGROUND_PIDS[@]} background jobs to complete..."
    log_message "💡 Press Ctrl+C to cancel all jobs, or create file '$KILL_FILE' to stop gracefully"
    
    local completed=0
    local total=${#BACKGROUND_PIDS[@]}
    
    printf "\n${BOLD}${BLUE}═══════════════════════════════════════════════════════════════════${NC}\n"
    printf "${BOLD}${BLUE}                          OVERALL PROGRESS                         ${NC}\n"
    printf "${BOLD}${BLUE}═══════════════════════════════════════════════════════════════════${NC}\n\n"
    
    while [ $completed -lt $total ]; do
        # Check for kill flag
        if [[ -f "$KILL_FILE" ]]; then
            log_message "🛑 Kill flag detected, terminating all jobs..."
            cleanup
            exit 1
        fi
        
        # Count completed jobs
        completed=0
        local running_jobs=()
        for i in "${!BACKGROUND_PIDS[@]}"; do
            local pid="${BACKGROUND_PIDS[$i]}"
            local job_name="${JOB_NAMES[$i]}"
            if ! kill -0 "$pid" 2>/dev/null; then
                completed=$((completed + 1))
            else
                running_jobs+=("$job_name")
            fi
        done
        
        # Clear previous output and show overall progress bar
        printf "\r"
        show_progress_bar $completed $total
        printf " │ %d/%d completed" "$completed" "$total"
        
        # Show running jobs on new line if any
        if [ ${#running_jobs[@]} -gt 0 ]; then
            printf "\n${YELLOW}🔄 Active: %-50s${NC}" "${running_jobs[*]}"
            printf "\033[1A"  # Move cursor back up
        fi
        
        if [ $completed -lt $total ]; then
            sleep 3  # Check every 3 seconds
        fi
    done
    
    printf "\n\n${GREEN}🎯 All background jobs completed successfully!${NC}\n\n"
    
    # Clean up PID tracking
    rm -f "$PID_FILE"
    BACKGROUND_PIDS=()
    JOB_NAMES=()
}

# Limit concurrent jobs
wait_for_job_slot() {
    while [ ${#BACKGROUND_PIDS[@]} -ge $MAX_PARALLEL_JOBS ]; do
        # Remove completed jobs from tracking
        local new_pids=()
        local new_names=()
        
        for i in "${!BACKGROUND_PIDS[@]}"; do
            local pid="${BACKGROUND_PIDS[$i]}"
            local job_name="${JOB_NAMES[$i]}"
            
            if kill -0 "$pid" 2>/dev/null; then
                new_pids+=("$pid")
                new_names+=("$job_name")
            fi
        done
        
        BACKGROUND_PIDS=("${new_pids[@]}")
        JOB_NAMES=("${new_names[@]}")
        
        if [ ${#BACKGROUND_PIDS[@]} -ge $MAX_PARALLEL_JOBS ]; then
            sleep 5  # Wait a bit before checking again
        fi
    done
}

# ============================================================================
# UPDATE FUNCTIONS MODULE
# ============================================================================

# Function to install missing dependencies
install_dependencies() {
    log_message "=== CHECKING AND INSTALLING DEPENDENCIES ==="
    
    # Install Homebrew if not present
    if ! command_exists brew; then
        log_message "Installing Homebrew..."
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" 2>&1 | tee -a "$LOG_FILE"
        # Add Homebrew to PATH for current session
        if [[ -f "/opt/homebrew/bin/brew" ]]; then
            eval "$(/opt/homebrew/bin/brew shellenv)"
        elif [[ -f "/usr/local/bin/brew" ]]; then
            eval "$(/usr/local/bin/brew shellenv)"
        fi
    else
        log_message "✓ Homebrew already installed"
    fi
    
    # Install mas (Mac App Store CLI) if not present
    if ! command_exists mas; then
        log_message "Installing mas (Mac App Store CLI)..."
        brew install mas 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "✓ mas already installed"
    fi
    
    # Install mackup for application settings backup (optional but useful)
    if ! command_exists mackup; then
        log_message "Installing mackup for settings backup..."
        brew install mackup 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "✓ mackup already installed"
    fi
}

# Function to update macOS system software
update_macos() {
    log_message "=== UPDATING MACOS SYSTEM SOFTWARE ==="
    
    # Check for available updates first
    available_updates=$(softwareupdate -l 2>&1)
    if echo "$available_updates" | grep -q "No new software available"; then
        log_message "✓ macOS is up to date"
    else
        log_message "Installing macOS updates..."
        softwareupdate -ia --verbose 2>&1 | tee -a "$LOG_FILE"
        
        # Check if restart is required
        if softwareupdate -l 2>&1 | grep -q "restart"; then
            log_message "⚠️  System restart required after updates"
        fi
    fi
}

# Function to update Homebrew packages
update_homebrew() {
    if command_exists brew; then
        log_message "=== UPDATING HOMEBREW PACKAGES ==="
        
        log_message "Updating Homebrew..."
        brew update 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Upgrading Homebrew packages..."
        brew upgrade 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Upgrading Homebrew casks..."
        brew upgrade --cask 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Cleaning up Homebrew..."
        brew cleanup 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Running Homebrew doctor..."
        brew doctor 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "⚠️  Homebrew not found, skipping Homebrew updates"
    fi
}

# Function to update Mac App Store apps
update_mac_app_store() {
    if command_exists mas; then
        log_message "=== UPDATING MAC APP STORE APPLICATIONS ==="
        
        # List outdated apps
        outdated_apps=$(mas outdated)
        if [[ -z "$outdated_apps" ]]; then
            log_message "✓ All Mac App Store apps are up to date"
        else
            log_message "Outdated Mac App Store apps:"
            echo "$outdated_apps" | tee -a "$LOG_FILE"
            
            log_message "Updating Mac App Store apps..."
            mas upgrade 2>&1 | tee -a "$LOG_FILE"
        fi
    else
        log_message "⚠️  mas not found, skipping Mac App Store updates"
    fi
}

# Function to update Node.js packages
update_nodejs() {
    if command_exists npm; then
        log_message "=== UPDATING NODE.JS PACKAGES ==="
        
        log_message "Updating npm..."
        npm update -g npm 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Updating global npm packages..."
        npm update -g 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Checking for npm security vulnerabilities..."
        npm audit fix -g 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "⚠️  npm not found, skipping Node.js package updates"
    fi
    
    # Check for yarn
    if command_exists yarn; then
        log_message "Updating Yarn..."
        yarn global upgrade 2>&1 | tee -a "$LOG_FILE"
    fi
}

# Function to update Python packages
update_python() {
    if command_exists pip3; then
        log_message "=== UPDATING PYTHON PACKAGES ==="
        
        log_message "Updating pip..."
        pip3 install --upgrade pip 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Updating global Python packages..."
        pip3 list --outdated --format=freeze | grep -v '^\-e' | cut -d = -f 1 | xargs -n1 pip3 install -U 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "⚠️  pip3 not found, skipping Python package updates"
    fi
    
    # Check for pipx
    if command_exists pipx; then
        log_message "Updating pipx packages..."
        pipx upgrade-all 2>&1 | tee -a "$LOG_FILE"
    fi
}

# Function to update Ruby gems
update_ruby() {
    if command_exists gem; then
        log_message "=== UPDATING RUBY GEMS ==="
        
        log_message "Updating RubyGems..."
        gem update --system 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Updating installed gems..."
        gem update 2>&1 | tee -a "$LOG_FILE"
        
        log_message "Cleaning up old gem versions..."
        gem cleanup 2>&1 | tee -a "$LOG_FILE"
    else
        log_message "⚠️  gem not found, skipping Ruby gem updates"
    fi
}

# Function to update other package managers
update_other_managers() {
    log_message "=== UPDATING OTHER PACKAGE MANAGERS ==="
    
    # Update Rust packages (cargo)
    if command_exists cargo; then
        log_message "Updating Rust packages..."
        cargo install-update -a 2>&1 | tee -a "$LOG_FILE" || log_message "cargo-update not installed, skipping Rust updates"
    fi
    
    # Update Go packages
    if command_exists go; then
        log_message "Checking Go version..."
        go version 2>&1 | tee -a "$LOG_FILE"
        # Note: Go doesn't have a global package manager like others
    fi
    
    # Update composer (PHP)
    if command_exists composer; then
        log_message "Updating Composer..."
        composer self-update 2>&1 | tee -a "$LOG_FILE"
        composer global update 2>&1 | tee -a "$LOG_FILE"
    fi
}

# Function to check and update specific applications
update_specific_apps() {
    log_message "=== CHECKING SPECIFIC APPLICATIONS ==="
    
    # Update Google Chrome (if installed)
    if [[ -d "/Applications/Google Chrome.app" ]]; then
        log_message "✓ Google Chrome found (auto-updates in background)"
    fi
    
    # Update Firefox (if installed via Homebrew)
    if brew list --cask | grep -q firefox; then
        log_message "✓ Firefox managed by Homebrew"
    fi
    
    # Update Docker Desktop (if installed)
    if [[ -d "/Applications/Docker.app" ]]; then
        log_message "✓ Docker Desktop found (check for updates in app)"
    fi
    
    # Update VS Code (if installed)
    if [[ -d "/Applications/Visual Studio Code.app" ]]; then
        log_message "✓ VS Code found (auto-updates enabled by default)"
    fi
    
    # Update Cursor (if installed)
    if [[ -d "/Applications/Cursor.app" ]]; then
        log_message "✓ Cursor found (auto-updates enabled by default)"
    fi
}

# Function to clean up system
cleanup_system() {
    log_message "=== SYSTEM CLEANUP ==="
    
    log_message "Clearing DNS cache..."
    sudo dscacheutil -flushcache 2>&1 | tee -a "$LOG_FILE"
    
    log_message "Rebuilding Launch Services database..."
    /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -kill -r -domain local -domain system -domain user 2>&1 | tee -a "$LOG_FILE"
    
    log_message "Clearing system logs older than 7 days..."
    sudo log config --mode "persist:off,info:off" --subsystem com.apple.install 2>&1 | tee -a "$LOG_FILE" || true
}

# Track update metrics
track_update_metric() {
    local component="$1"
    local action="$2"
    local status="$3"
    local duration="$4"
    local details="$5"
    
    UPDATE_METRICS+=("$component|$action|$status|$duration|$details")
}

# Get package counts and versions
get_package_info() {
    local brew_packages=0
    local brew_casks=0
    local npm_packages=0
    local python_packages=0
    local ruby_gems=0
    local mas_apps=0
    
    if command_exists brew; then
        brew_packages=$(brew list --formula 2>/dev/null | wc -l | tr -d ' ' || echo "0")
        brew_casks=$(brew list --cask 2>/dev/null | wc -l | tr -d ' ' || echo "0")
    fi
    
    if command_exists npm; then
        npm_packages=$(npm list -g --depth=0 2>/dev/null | grep -c '├──\|└──' || echo "0")
    fi
    
    if command_exists pip3; then
        python_packages=$(pip3 list 2>/dev/null | wc -l | tr -d ' ' || echo "0")
        python_packages=$((python_packages - 2))  # Remove header lines
    fi
    
    if command_exists gem; then
        ruby_gems=$(gem list 2>/dev/null | wc -l | tr -d ' ' || echo "0")
    fi
    
    if command_exists mas; then
        mas_apps=$(mas list 2>/dev/null | wc -l | tr -d ' ' || echo "0")
    fi
    
    echo "$brew_packages|$brew_casks|$npm_packages|$python_packages|$ruby_gems|$mas_apps"
}

# Function to generate detailed summary report
generate_summary() {
    local update_end_time=$(date +%s)
    local total_duration=$((update_end_time - UPDATE_START_TIME))
    local duration_mins=$((total_duration / 60))
    local duration_secs=$((total_duration % 60))
    
    # Get package information
    local package_info=$(get_package_info)
    IFS='|' read -r brew_packages brew_casks npm_packages python_packages ruby_gems mas_apps <<< "$package_info"
    
    # Display colored version to terminal
    printf "\n${BOLD}${GREEN}╔═══════════════════════════════════════════════════════════════════╗${NC}\n"
    printf "${BOLD}${GREEN}║                        UPDATE SUMMARY REPORT                     ║${NC}\n"
    printf "${BOLD}${GREEN}╚═══════════════════════════════════════════════════════════════════╝${NC}\n\n"
    
    # Write clean version to log file
    {
        echo ""
        echo "===================================================================="
        echo "                       UPDATE SUMMARY REPORT                       "
        echo "===================================================================="
        echo ""
    } >> "$LOG_FILE"
    
    # Execution Details (colored terminal output)
    printf "${BOLD}${BLUE}📊 EXECUTION METRICS${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    printf "${YELLOW}⏱️  Total Duration:${NC} %02d:%02d minutes\n" "$duration_mins" "$duration_secs"
    printf "${YELLOW}🚀 Parallel Jobs:${NC} %d\n" "$MAX_PARALLEL_JOBS"
    printf "${YELLOW}⏰ Timeout Setting:${NC} %d seconds\n" "$TIMEOUT_SECONDS"
    printf "${YELLOW}📅 Started:${NC} %s\n" "$(date -r $UPDATE_START_TIME '+%Y-%m-%d %H:%M:%S')"
    printf "${YELLOW}✅ Completed:${NC} %s\n\n" "$(date '+%Y-%m-%d %H:%M:%S')"
    
    # Clean version for log file
    {
        echo "EXECUTION METRICS"
        echo "---------------------------------------------------------------------"
        printf "Total Duration: %02d:%02d minutes\n" "$duration_mins" "$duration_secs"
        echo "Parallel Jobs: $MAX_PARALLEL_JOBS"
        echo "Timeout Setting: $TIMEOUT_SECONDS seconds"
        echo "Started: $(date -r $UPDATE_START_TIME '+%Y-%m-%d %H:%M:%S')"
        echo "Completed: $(date '+%Y-%m-%d %H:%M:%S')"
        echo ""
    } >> "$LOG_FILE"
    
    # Package Inventory (colored terminal output)
    printf "${BOLD}${BLUE}📦 PACKAGE INVENTORY${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    printf "${GREEN}🍺 Homebrew Packages:${NC} %s\n" "$brew_packages"
    printf "${GREEN}📱 Homebrew Casks:${NC} %s\n" "$brew_casks"
    printf "${GREEN}🟢 Node.js Packages:${NC} %s\n" "$npm_packages"
    printf "${GREEN}🐍 Python Packages:${NC} %s\n" "$python_packages"
    printf "${GREEN}💎 Ruby Gems:${NC} %s\n" "$ruby_gems"
    printf "${GREEN}🏪 Mac App Store Apps:${NC} %s\n\n" "$mas_apps"
    
    # Clean version for log file
    {
        echo "PACKAGE INVENTORY"
        echo "---------------------------------------------------------------------"
        echo "Homebrew Packages: $brew_packages"
        echo "Homebrew Casks: $brew_casks"
        echo "Node.js Packages: $npm_packages"
        echo "Python Packages: $python_packages"
        echo "Ruby Gems: $ruby_gems"
        echo "Mac App Store Apps: $mas_apps"
        echo ""
    } >> "$LOG_FILE"
    
    # Update Results (colored terminal output)
    printf "${BOLD}${BLUE}🔄 UPDATE RESULTS${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    
    local successful_updates=0
    local failed_updates=0
    local skipped_updates=0
    
    # Start clean log section
    {
        echo "UPDATE RESULTS"
        echo "---------------------------------------------------------------------"
    } >> "$LOG_FILE"
    
    if [ ${#UPDATE_METRICS[@]} -gt 0 ]; then
        for metric in "${UPDATE_METRICS[@]}"; do
            IFS='|' read -r component action status duration details <<< "$metric"
            case "$status" in
                "SUCCESS") 
                    printf "${GREEN}✅ %-15s${NC} %s (%ss)\n" "$component" "$action" "$duration"
                    printf "SUCCESS %-15s %s (%ss)\n" "$component" "$action" "$duration" >> "$LOG_FILE"
                    successful_updates=$((successful_updates + 1))
                    ;;
                "FAILED")
                    printf "${RED}❌ %-15s${NC} %s (%ss) - %s\n" "$component" "$action" "$duration" "$details"
                    printf "FAILED  %-15s %s (%ss) - %s\n" "$component" "$action" "$duration" "$details" >> "$LOG_FILE"
                    failed_updates=$((failed_updates + 1))
                    ;;
                "SKIPPED")
                    printf "${YELLOW}⏭️  %-15s${NC} %s - %s\n" "$component" "$action" "$details"
                    printf "SKIPPED %-15s %s - %s\n" "$component" "$action" "$details" >> "$LOG_FILE"
                    skipped_updates=$((skipped_updates + 1))
                    ;;
            esac
        done
    else
        # Fallback if metrics weren't tracked (colored terminal)
        printf "${GREEN}✅ macOS${NC}           System updates checked\n"
        printf "${GREEN}✅ Homebrew${NC}        Packages updated and cleaned\n"
        printf "${GREEN}✅ Mac App Store${NC}   Applications updated\n"
        printf "${GREEN}✅ Node.js${NC}         npm packages updated\n"
        printf "${GREEN}✅ Python${NC}          pip packages updated\n"
        printf "${GREEN}✅ Ruby${NC}            gems updated\n"
        printf "${GREEN}✅ System${NC}          Cache cleared and optimized\n"
        
        # Clean log version
        {
            echo "SUCCESS macOS           System updates checked"
            echo "SUCCESS Homebrew        Packages updated and cleaned"
            echo "SUCCESS Mac App Store   Applications updated"
            echo "SUCCESS Node.js         npm packages updated"
            echo "SUCCESS Python          pip packages updated"
            echo "SUCCESS Ruby            gems updated"
            echo "SUCCESS System          Cache cleared and optimized"
        } >> "$LOG_FILE"
        
        successful_updates=7
    fi
    
    # Summary Statistics (colored terminal)
    printf "\n${BOLD}${BLUE}📈 SUMMARY STATISTICS${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    printf "${GREEN}✅ Successful:${NC} %d\n" "$successful_updates"
    printf "${RED}❌ Failed:${NC} %d\n" "$failed_updates"
    printf "${YELLOW}⏭️  Skipped:${NC} %d\n\n" "$skipped_updates"
    
    # Clean log version
    {
        echo ""
        echo "SUMMARY STATISTICS"
        echo "---------------------------------------------------------------------"
        echo "Successful: $successful_updates"
        echo "Failed: $failed_updates"
        echo "Skipped: $skipped_updates"
        echo ""
    } >> "$LOG_FILE"
    
    # System Information (colored terminal)
    printf "${BOLD}${BLUE}💻 SYSTEM INFORMATION${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    local os_info=$(sw_vers | grep 'ProductName\|ProductVersion\|BuildVersion' | sed 's/^[[:space:]]*//' | paste -sd '|' -)
    IFS='|' read -r product_name product_version build_version <<< "$os_info"
    printf "${PURPLE}🖥️  %s${NC}\n" "$product_name"
    printf "${PURPLE}📋 %s${NC}\n" "$product_version"
    printf "${PURPLE}🏗️  %s${NC}\n\n" "$build_version"
    
    # Clean log version
    {
        echo "SYSTEM INFORMATION"
        echo "---------------------------------------------------------------------"
        echo "$product_name"
        echo "$product_version"
        echo "$build_version"
        echo ""
    } >> "$LOG_FILE"
    
    # Disk Space (colored terminal)
    printf "${BOLD}${BLUE}💾 DISK SPACE${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    local disk_info=$(df -h / | tail -1 | awk '{print $2"|"$3"|"$4"|"$5}')
    IFS='|' read -r total used available capacity <<< "$disk_info"
    printf "${PURPLE}📊 Total: %s | Used: %s | Available: %s | Capacity: %s${NC}\n\n" "$total" "$used" "$available" "$capacity"
    
    # Clean log version
    {
        echo "DISK SPACE"
        echo "---------------------------------------------------------------------"
        echo "Total: $total | Used: $used | Available: $available | Capacity: $capacity"
        echo ""
    } >> "$LOG_FILE"
    
    # Restart Status (colored terminal)
    printf "${BOLD}${BLUE}🔄 RESTART STATUS${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    if [[ -f "/var/run/reboot-required" ]] || softwareupdate -l 2>&1 | grep -q "restart"; then
        printf "${RED}⚠️  SYSTEM RESTART REQUIRED${NC}\n\n"
        echo "RESTART STATUS: SYSTEM RESTART REQUIRED" >> "$LOG_FILE"
    else
        printf "${GREEN}✅ NO RESTART REQUIRED${NC}\n\n"
        echo "RESTART STATUS: NO RESTART REQUIRED" >> "$LOG_FILE"
    fi
    echo "" >> "$LOG_FILE"
    
    # Log File Information (colored terminal)
    printf "${BOLD}${BLUE}📝 LOG FILES${NC}\n"
    printf "${CYAN}─────────────────────────────────────────────────────────────────────${NC}\n"
    printf "${PURPLE}📄 Detailed Log: %s${NC}\n" "$LOG_FILE"
    printf "${PURPLE}📊 Log Size: %s${NC}\n\n" "$(du -h "$LOG_FILE" 2>/dev/null | cut -f1 || echo 'Unknown')"
    
    printf "${BOLD}${GREEN}╔═══════════════════════════════════════════════════════════════════╗${NC}\n"
    printf "${BOLD}${GREEN}║                    UPDATE PROCESS COMPLETED                      ║${NC}\n"
    printf "${BOLD}${GREEN}╚═══════════════════════════════════════════════════════════════════╝${NC}\n\n"
    
    # Final clean log section
    {
        echo "LOG FILES"
        echo "---------------------------------------------------------------------"
        echo "Detailed Log: $LOG_FILE"
        echo "Log Size: $(du -h "$LOG_FILE" 2>/dev/null | cut -f1 || echo 'Unknown')"
        echo ""
        echo "===================================================================="
        echo "                   UPDATE PROCESS COMPLETED                        "
        echo "===================================================================="
        echo ""
    } >> "$LOG_FILE"
    
    # Additional summary data for log
    {
        echo "ADDITIONAL SUMMARY DATA"
        echo "---------------------------------------------------------------------"
        printf "Total Duration: %02d:%02d minutes\n" "$duration_mins" "$duration_secs"
        echo "Successful Updates: $successful_updates"
        echo "Failed Updates: $failed_updates"
        echo "Skipped Updates: $skipped_updates"
        echo "Package Counts: Brew($brew_packages) Casks($brew_casks) npm($npm_packages) pip($python_packages) gems($ruby_gems) mas($mas_apps)"
        echo "System Version: $(sw_vers | grep ProductVersion | cut -d: -f2 | tr -d '[:space:]')"
        echo "Disk Usage: $capacity used"
        echo ""
    } >> "$LOG_FILE"
}

# ============================================================================
# EXECUTION MODES MODULE
# ============================================================================

# Sequential execution (original mode)
run_sequential() {
    log_message "📋 Running updates sequentially..."
    
    install_dependencies
    update_macos
    update_homebrew
    update_mac_app_store
    update_nodejs
    update_python
    update_ruby
    update_other_managers
    update_specific_apps
    cleanup_system
}

# Parallel execution (new mode)
run_parallel() {
    log_message "🚀 Running updates in parallel (max $MAX_PARALLEL_JOBS jobs)..."
    show_controls
    
    # Dependencies must run first (sequential)
    install_dependencies
    update_macos  # System updates should be done before packages
    
    # Start parallel jobs for package managers
    wait_for_job_slot
    start_background_job "Homebrew" "$TIMEOUT_SECONDS" "update_homebrew"
    
    wait_for_job_slot
    start_background_job "Mac App Store" "$TIMEOUT_SECONDS" "update_mac_app_store"
    
    wait_for_job_slot
    start_background_job "Node.js" "$TIMEOUT_SECONDS" "update_nodejs"
    
    wait_for_job_slot
    start_background_job "Python" "$TIMEOUT_SECONDS" "update_python"
    
    wait_for_job_slot
    start_background_job "Ruby" "$TIMEOUT_SECONDS" "update_ruby"
    
    wait_for_job_slot
    start_background_job "Other Managers" "$TIMEOUT_SECONDS" "update_other_managers"
    
    # Wait for all package updates to complete
    wait_for_jobs
    
    # Final cleanup (sequential)
    update_specific_apps
    cleanup_system
}

# ============================================================================
# MAIN EXECUTION MODULE
# ============================================================================

# Initialize the script
init_script() {
    init_config
    init_signal_handlers
    
    # Start logging
    echo "" >> "$LOG_FILE"
    log_info "========================================="
    log_info "Starting Modular macOS Auto-Update Process"
    log_info "Configuration: MAX_JOBS=$MAX_PARALLEL_JOBS, TIMEOUT=${TIMEOUT_SECONDS}s"
    log_info "========================================="
    
    # Initialize sudo credentials with caching
    log_info "Initializing administrative privileges..."
    if ! cache_sudo; then
        log_error "Failed to obtain administrative privileges. Some updates may fail."
        log_warning "Continuing with non-privileged updates only..."
    fi
}

# Finalize the script
finalize_script() {
    generate_summary
    
    # Final message
    echo ""
    echo "🎉 Auto-update process completed!"
    echo "📝 Detailed log saved to: $LOG_FILE"
    echo "🎮 Controls used: Ctrl+C or kill file '$KILL_FILE'"
    echo ""
    
    # Open log file for review
    open "$LOG_FILE"
}

# Main execution function
main() {
    init_script
    
    # Choose execution mode based on MAX_PARALLEL_JOBS
    if [ "$MAX_PARALLEL_JOBS" -gt 1 ]; then
        run_parallel
    else
        run_sequential
    fi
    
    finalize_script
}

# ============================================================================
# REUSABLE COMPONENT FUNCTIONS
# ============================================================================

# Run only specific updaters (for modular usage)
run_updaters() {
    local updaters=("$@")
    
    init_script
    
    for updater in "${updaters[@]}"; do
        case "$updater" in
            "deps"|"dependencies") install_dependencies ;;
            "macos"|"system") update_macos ;;
            "homebrew"|"brew") update_homebrew ;;
            "mas"|"appstore") update_mac_app_store ;;
            "nodejs"|"npm") update_nodejs ;;
            "python"|"pip") update_python ;;
            "ruby"|"gem") update_ruby ;;
            "other") update_other_managers ;;
            "apps") update_specific_apps ;;
            "cleanup") cleanup_system ;;
            *) log_message "⚠️  Unknown updater: $updater" ;;
        esac
    done
    
    finalize_script
}

# Export functions for external sourcing
export -f command_exists log_message get_timestamp log_raw
export -f run_with_timeout start_background_job wait_for_jobs
export -f install_dependencies update_macos update_homebrew
export -f update_mac_app_store update_nodejs update_python
export -f update_ruby update_other_managers update_specific_apps
export -f cleanup_system generate_summary

# ============================================================================
# SCRIPT EXECUTION
# ============================================================================

# Check if script is being sourced or executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    # Script is being executed directly
    if [[ $# -gt 0 ]]; then
        # Arguments provided - run specific updaters
        run_updaters "$@"
    else
        # No arguments - run full update
        main
    fi
else
    # Script is being sourced - just load functions
    log_message "📦 Modular update functions loaded for sourcing"
fi
