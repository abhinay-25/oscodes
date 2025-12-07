#include <fcntl.h>
#include <unistd.h>

int main() {
    int fd = open("file.txt", O_CREAT | O_WRONLY, 0644);
    close(fd);
    return 0;
}
#include <fcntl.h>
#include <unistd.h>

int main() {
    int fd = open("file.txt", O_WRONLY);
    write(fd, "Hello", 5);
    close(fd);
    return 0;
}
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>

int main() {
    int fd = open("file.txt", O_RDONLY);
    char buffer[50];

    int n = read(fd, buffer, sizeof(buffer));
    buffer[n] = '\0';

    printf("Read: %s\n", buffer);
    close(fd);
    return 0;
}
#include <unistd.h>

int main() {
    int fd = 1;
    close(fd);
    return 0;
}
#include <unistd.h>

int main() {
    link("file1.txt", "file2.txt");
    return 0;
}
#include <unistd.h>

int main() {
    unlink("file2.txt");
    return 0;
}
#include <sys/stat.h>

int main() {
    chmod("file1.txt", 0777);  // rwxrwxrwx
    return 0;
}
#include <unistd.h>

int main() {
    // Works only if run as root
    chown("file1.txt", 1000, 1000);
    return 0;
}
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>

int main() {
    int fd = open("file1.txt", O_RDONLY);
    char buf[10];

    lseek(fd, 6, SEEK_SET);
    read(fd, buf, 5);
    buf[5] = '\0';

    printf("Data: %s\n", buf);
    close(fd);
    return 0;
}
#include <sys/mount.h>

int main() {
    // will work only with sudo and correct paths
    mount("/dev/sdb1", "/mnt/mydisk", "ext4", 0, NULL);
    return 0;
}
#include <sys/mount.h>

int main() {
    umount("/mnt/mydisk");
    return 0;
}
##combined code
/*
 * syscalls_demo.c
 *
 * Demonstrates:
 *  - open(), write(), read(), close()
 *  - link(), unlink()
 *  - chmod(), chown()
 *  - lseek()
 *  - mount(), umount (using mount() and umount2())
 *
 * Compile:
 *   gcc -Wall -O2 -o syscalls_demo syscalls_demo.c
 *
 * Run:
 *   ./syscalls_demo         (most operations; mount requires root)
 *   sudo ./syscalls_demo    (to test mount/umount and chown to other owners)
 */

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/mount.h>
#include <string.h>
#include <errno.h>
#include <pwd.h>

static void perror_prefix(const char *msg) {
    fprintf(stderr, "%s: %s\n", msg, strerror(errno));
}

int main(void) {
    const char *file = "demo_file.txt";
    const char *hardlink = "demo_file_hardlink.txt";
    const char *mountpoint = "/tmp/syscall_demo_mount";
    int fd = -1;

    printf("=== Starting system call demo ===\n\n");

    /* 1) open() - create file for read/write */
    fd = open(file, O_CREAT | O_RDWR, 0644);
    if (fd < 0) {
        perror_prefix("open()");
        goto cleanup;
    }
    printf("[open] Created and opened %s -> fd=%d\n", file, fd);

    /* 2) write() - write some data */
    const char *msg = "Hello from system calls demo!\n";
    ssize_t wrote = write(fd, msg, strlen(msg));
    if (wrote < 0) {
        perror_prefix("write()");
        goto cleanup;
    }
    printf("[write] Wrote %zd bytes to %s\n", wrote, file);

    /* 3) lseek() - move file offset back to beginning */
    off_t off = lseek(fd, 0, SEEK_SET);
    if (off == (off_t)-1) {
        perror_prefix("lseek()");
        goto cleanup;
    }
    printf("[lseek] Reset file offset to %jd\n", (intmax_t)off);

    /* 4) read() - read back the content */
    char buf[256];
    ssize_t r = read(fd, buf, sizeof(buf) - 1);
    if (r < 0) {
        perror_prefix("read()");
        goto cleanup;
    }
    buf[r] = '\0';
    printf("[read] Read %zd bytes: ---\n%s---\n", r, buf);

    /* 5) link() - create a hard link (another name pointing to same inode) */
    if (link(file, hardlink) < 0) {
        perror_prefix("link()");
    } else {
        printf("[link] Created hard link %s -> %s\n", hardlink, file);
    }

    /* 6) chmod() - change permissions to rw-rw-r-- (0664) */
    if (chmod(file, 0664) < 0) {
        perror_prefix("chmod()");
    } else {
        printf("[chmod] Changed permissions of %s to 0664\n", file);
    }

    /* 7) chown() - change owner/group (this usually requires root to change to other users)
     * We'll attempt to set owner to current user (safe) and show result.
     */
    uid_t myuid = getuid();
    gid_t mygid = getgid();
    if (chown(file, myuid, mygid) < 0) {
        perror_prefix("chown()");
    } else {
        printf("[chown] Set owner:group of %s to uid=%d gid=%d\n", file, (int)myuid, (int)mygid);
    }

    /* 8) Demonstrate lseek again: append and then read last bytes */
    if (lseek(fd, 0, SEEK_END) == (off_t)-1) {
        perror_prefix("lseek(SEEK_END)");
    } else {
        const char *tail = "Appending a second line.\n";
        if (write(fd, tail, strlen(tail)) < 0) {
            perror_prefix("write(append)");
        } else {
            printf("[write] Appended extra line to %s\n", file);
        }
    }

    /* Move to start and read small chunk */
    if (lseek(fd, 0, SEEK_SET) == (off_t)-1) {
        perror_prefix("lseek(SEEK_SET)");
    } else {
        ssize_t r2 = read(fd, buf, 64);
        if (r2 < 0) perror_prefix("read()");
        else {
            buf[r2] = '\0';
            printf("[read] First 64 bytes:\n%s\n", buf);
        }
    }

    /* 9) close() */
    if (close(fd) < 0) {
        perror_prefix("close()");
    } else {
        printf("[close] Closed fd=%d\n", fd);
        fd = -1;
    }

    /* 10) Read via the hard link to show it's same contents */
    int fd2 = open(hardlink, O_RDONLY);
    if (fd2 < 0) {
        perror_prefix("open(hardlink)");
    } else {
        ssize_t r3 = read(fd2, buf, sizeof(buf) - 1);
        if (r3 < 0) perror_prefix("read(hardlink)");
        else {
            buf[r3] = '\0';
            printf("[read] Content read via hardlink (%s):\n%s\n", hardlink, buf);
        }
        close(fd2);
    }

    /* 11) unlink() - remove the hard link (the original filename still exists) */
    if (unlink(hardlink) < 0) {
        perror_prefix("unlink(hardlink)");
    } else {
        printf("[unlink] Removed hard link %s\n", hardlink);
    }

    /*
     * 12) mount() and umount()
     * We'll try to mount a tmpfs at /tmp/syscall_demo_mount.
     * Mount requires root; if not root, the mount() call will fail and we print the reason.
     */
    if (mkdir(mountpoint, 0755) < 0 && errno != EEXIST) {
        perror_prefix("mkdir(mountpoint)");
    } else {
        printf("[mkdir] Ensured mountpoint exists: %s\n", mountpoint);
    }

    printf("[mount] Attempting to mount a tmpfs at %s (requires root)...\n", mountpoint);
    /* source "tmpfs" is conventional for tmpfs mounts; data can specify options */
    const char *fs_type = "tmpfs";
    const char *mount_data = "size=1M";
    if (mount("tmpfs", mountpoint, fs_type, 0, (void *)mount_data) < 0) {
        perror_prefix("mount()");
        printf("[mount] (If not root, run: sudo ./syscalls_demo to test mount/umount)\n");
    } else {
        printf("[mount] Mounted tmpfs at %s\n", mountpoint);

        /* Create a file inside mount and write to it to show it's usable */
        char mpath[512];
        snprintf(mpath, sizeof(mpath), "%s/%s", mountpoint, "mounted_file.txt");
        int mfd = open(mpath, O_CREAT | O_WRONLY, 0644);
        if (mfd < 0) {
            perror_prefix("open(mounted_file)");
        } else {
            const char *mmsg = "Data inside tmpfs mount.\n";
            if (write(mfd, mmsg, strlen(mmsg)) < 0) perror_prefix("write(mounted_file)");
            else printf("[write] Wrote to %s\n", mpath);
            close(mfd);
        }

        /* unmount using umount2 (safer) */
        if (umount2(mountpoint, 0) < 0) {
            perror_prefix("umount2()");
        } else {
            printf("[umount] Successfully unmounted %s\n", mountpoint);
        }
    }

    /* Cleanup: unlink the original file */
    if (unlink(file) < 0) {
        perror_prefix("unlink(file)");
    } else {
        printf("[unlink] Removed original file %s\n", file);
    }

    /* Remove mountpoint directory (best-effort). */
    if (rmdir(mountpoint) < 0) {
        /* If mount failed earlier, the dir is still safe to remove as non-root; ignore EEXIST/EISDIR errors */
        if (errno != ENOENT) {
            perror_prefix("rmdir(mountpoint)");
        }
    } else {
        printf("[rmdir] Removed mountpoint dir %s\n", mountpoint);
    }

cleanup:
    printf("\n=== Demo finished ===\n");
    return 0;
}

#include <stdio.h>
#include <unistd.h>

int main() {
    pid_t pid = fork();

    if (pid == 0)
        printf("Child process\n");
    else
        printf("Parent process\n");

    return 0;
}
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main() {
    pid_t pid = fork();

    if (pid == 0) {
        printf("Child: running...\n");
    } else {
        wait(NULL);   // parent waits
        printf("Parent: child finished.\n");
    }
    return 0;
}
#include <unistd.h>
#include <stdio.h>

int main() {
    pid_t pid = fork();

    if (pid == 0) {
        printf("Child: executing ls...\n");
        execl("/bin/ls", "ls", NULL);
        printf("exec failed\n");  // only if exec fails
    } else {
        wait(NULL);
    }
    return 0;
}
#include <stdio.h>
#include <unistd.h>

int main() {
    pid_t pid = fork();

    if (pid == 0) {
        printf("Child PID: %d\n", getpid());
    } else {
        printf("Parent PID: %d\n", getpid());
    }
    return 0;
}
#include <stdio.h>
#include <unistd.h>

int main() {
    pid_t pid = fork();

    if (pid == 0) {
        printf("Child sleeping...\n");
        sleep(2);
        printf("Child woke up.\n");
    } else {
        wait(NULL);
    }
    return 0;
}
#include <stdio.h>
#include <unistd.h>

int main() {
    pid_t pid = fork();

    if (pid == 0)
        printf("Child UID: %d\n", getuid());
    else {
        printf("Parent UID: %d\n", getuid());
        wait(NULL);
    }
    return 0;
}
#1. FCFS
print("\n--- FCFS ---")

n = int(input("Enter number of processes: "))

AT = []
BT = []

for i in range(n):
    AT.append(int(input(f"AT of P{i+1}: ")))
    BT.append(int(input(f"BT of P{i+1}: ")))

CT = [0]*n
time = 0

for i in range(n):

    if time < AT[i]:      # CPU idle
        time = AT[i]

    time += BT[i]
    CT[i] = time

print("\nAT\tBT\tCT\tTAT\tWT")
for i in range(n):
    TAT = CT[i] - AT[i]
    WT  = TAT - BT[i]
    print(f"{AT[i]}\t{BT[i]}\t{CT[i]}\t{TAT}\t{WT}")
#2. SJF (Non-preemptive)
print("\n--- SJF (Simplest) ---")

n = int(input("Enter number of processes: "))

AT = []
BT = []

for i in range(n):
    AT.append(int(input(f"AT of P{i+1}: ")))
    BT.append(int(input(f"BT of P{i+1}: ")))

# Pair AT and BT → then sort by BT
procs = list(zip(AT, BT))
procs.sort(key=lambda x: x[1])      # sort by BT only

CT = [0]*n
time = 0

for i in range(n):
    at = procs[i][0]
    bt = procs[i][1]

    if time < at:
        time = at

    time += bt
    CT[i] = time

print("\nAT\tBT\tCT\tTAT\tWT")
for i in range(n):
    at, bt = procs[i]
    TAT = CT[i] - at
    WT  = TAT - bt
    print(f"{at}\t{bt}\t{CT[i]}\t{TAT}\t{WT}")

#3. Round Robin
print("\n--- ROUND ROBIN (Simplest) ---")

n = int(input("Enter number of processes: "))

AT = []
BT = []

for i in range(n):
    AT.append(int(input(f"AT of P{i+1}: ")))
    BT.append(int(input(f"BT of P{i+1}: ")))

q = int(input("Time Quantum: "))

RT = BT[:]        # Remaining time
CT = [0]*n
time = 0
remaining = n

while remaining != 0:
    for i in range(n):

        if RT[i] > 0 and AT[i] <= time:

            if RT[i] <= q:
                time += RT[i]
                RT[i] = 0
                CT[i] = time
                remaining -= 1
            else:
                RT[i] -= q
                time += q

        elif RT[i] > 0 and AT[i] > time:
            time += 1

print("\nAT\tBT\tCT\tTAT\tWT")
for i in range(n):
    TAT = CT[i] - AT[i]
    WT  = TAT - BT[i]
    print(f"{AT[i]}\t{BT[i]}\t{CT[i]}\t{TAT}\t{WT}")


#FIFO PAGE REPLACEMENT
print("\n--- FIFO Page Replacement ---")

pages = list(map(int, input("Enter pages: ").split()))
f = int(input("Enter number of frames: "))

frames = [-1] * f
pointer = 0
faults = 0

for p in pages:
    if p not in frames:               # page fault
        frames[pointer] = p           # replace oldest frame
        pointer = (pointer + 1) % f   # cycle pointer
        faults += 1
    print("Frames:", frames)

print("\nTotal Page Faults:", faults)
#LRU PAGE REPLACEMENT
print("\n--- LRU Page Replacement ---")

pages = list(map(int, input("Enter pages: ").split()))
f = int(input("Enter number of frames: "))

frames = [-1] * f
last_used = [0] * f
time = 0
faults = 0

for p in pages:
    time += 1

    if p in frames:                   # PAGE HIT
        i = frames.index(p)
        last_used[i] = time          # update recent use time

    else:                             # PAGE FAULT
        faults += 1

        if -1 in frames:             # empty frame
            i = frames.index(-1)
        else:
            i = last_used.index(min(last_used))   # LRU frame

        frames[i] = p
        last_used[i] = time

    print("Frames:", frames)

print("\nTotal Page Faults:", faults)

#BANKER’S ALGO
print("\n--- BANKER'S ALGORITHM (Very Simple) ---")

# Allocation (resources already given)
alloc = [
    [0, 1, 0],
    [2, 0, 0],
    [3, 0, 2],
    [2, 1, 1],
    [0, 0, 2]
]

# Maximum resources needed
maxm = [
    [7, 5, 3],
    [3, 2, 2],
    [9, 0, 2],
    [2, 2, 2],
    [4, 3, 3]
]

# Available resources
avail = [3, 3, 2]

# Need = Max - Alloc
need = [[maxm[i][j] - alloc[i][j] for j in range(3)] for i in range(5)]

finish = [0]*5
safe = []

# Safety Check
for _ in range(5):
    for i in range(5):
        if finish[i] == 0 and all(need[i][j] <= avail[j] for j in range(3)):
            # Process i can run → release resources
            for j in range(3):
                avail[j] += alloc[i][j]
            finish[i] = 1
            safe.append(i)

print("\nNeed Matrix:")
for row in need:
    print(row)

if len(safe) == 5:
    print("\nSAFE STATE")
    print("Safe Sequence:", safe)
else:
    print("\nUNSAFE STATE (Deadlock Possible)")

#detection 
print("\n--- DEADLOCK DETECTION (Simple) ---")

alloc = [
    [0, 1, 0],
    [2, 0, 0],
    [3, 0, 2],
    [2, 1, 1],
    [0, 0, 2]
]

request = [
    [0, 0, 0],
    [2, 0, 2],
    [0, 0, 0],
    [1, 0, 0],
    [0, 0, 2]
]

avail = [1, 0, 2]

finish = [0]*5

for _ in range(5):
    for i in range(5):
        if finish[i] == 0 and all(request[i][j] <= avail[j] for j in range(3)):
            for j in range(3):
                avail[j] += alloc[i][j]
            finish[i] = 1

deadlocked = [i for i in range(5) if finish[i] == 0]

if deadlocked:
    print("\nDEADLOCK DETECTED:", deadlocked)
else:
    print("\nNO DEADLOCK")

#1. CONTIGUOUS FILE ALLOCATION
print("\n--- CONTIGUOUS FILE ALLOCATION ---")

memory = [-1] * 50    # 50 blocks

start = 5             # starting block
length = 6            # file size (6 blocks)

print(f"Allocating from block {start} to {start+length-1}")

# Check if all blocks free
free = True
for i in range(start, start + length):
    if memory[i] != -1:
        free = False
        break

if free:
    for i in range(start, start + length):
        memory[i] = 1
    print("File allocated successfully.")
else:
    print("Cannot allocate (not enough contiguous space).")

#2. LINKED FILE ALLOCATION
print("\n--- LINKED FILE ALLOCATION ---")

memory = [-1] * 50

# Blocks assigned for file
blocks = [4, 12, 7, 25]

print("Blocks allocated (in order):", blocks)

# Mark blocks as used
for b in blocks:
    memory[b] = 1

# Create linked list representation
linked = {}
for i in range(len(blocks) - 1):
    linked[blocks[i]] = blocks[i+1]
linked[blocks[-1]] = -1   # end

print("\nLinked List:")
for k, v in linked.items():
    print(f"{k} -> {v}")
#3. INDEXED FILE ALLOCATION
print("\n--- INDEXED FILE ALLOCATION ---")

memory = [-1] * 50

# Index block for file
index_block = 3

# File blocks stored
file_blocks = [10, 15, 28, 6]

print("Index Block:", index_block)
print("File Blocks:", file_blocks)

# Mark index block and file blocks
memory[index_block] = 1
for b in file_blocks:
    memory[b] = 1

# Show index table
print("\nIndex Table:")
print(f"{index_block} -> {file_blocks}")
