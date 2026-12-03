# Session 1 
### 11-24-2026 4:55 PM
Before I start session 1, I would like to give my thoughts on the project.
The project uses a B-tree to store data similarly to a database.
There are keys and values associated to each entry in the B-tree.
The key acts as an identifier for the entry while the value is the data meant to be stored.
The index file stores everything using 512 byte blocks. 
The block id of the tree's root and the next block to be added to the file are both stored in block 0 (also called the header).
The header stores the magic number as well.
The magic number is an 8 byte value located at the top of the index file that indicates the type of file it is.
Each node of the B-tree is a subsequent block and can hold up to 19 keys.
The middle key moves up to the parent when a node becomes full balancing the tree.
The commands include create, insert, search, load, print, and extract.
I believe inserting will be the most difficult part of this project due to the balancing algorithm.
I chose to use Python because it's simple and the code I am the most familiar with.

For this session, I would like to implement the header and the create function.
I also want to implement functions for the big endian integers and 512 byte blocks.
The big endian function will convert a python integer into big endian order.
There will also be a reverse function converting big endian order to an integer.
I'll have a read function to view the contents of a block.
I'll also have a write function to change the contents of a block.
There will be a separate read and write function for the header.

NOTE: Timestamps indicate when the devlog entry was started.
I will do an initial entry before coding giving my thoughts and approach for the session, then a closing entry after coding which will state any challenges I came across and how I implemented my approach.

### 11-24-2026 6:30 PM
Big endian conversion functions, read/write block functions, read/write header functions, and the create function were all implemented.
I tested the create function which created an index file.
I checked its contents and it was exactly 512 bytes with the first 8 bytes being the magic number (4348PRJ3).
The tree was empty so the root id was 0 and the next block id was 1.

I ran into a small error trying to use python3 to run the project file on my computer.
I ended up just using "py" to run it instead since python3 kept giving me a Microsoft Store message.

I added some error handling to protect against invalid arguments, a file that already exists, and an unknown command.
I tested the create function on an index file that already exists, then with a missing argument.
Both gave the expected errors.
Lastly, I tested on an invalid command which also returned the expected error.

Next session, I want to create the structure for the B-Tree and implement the search command.
I expect coding the B-Tree will be the most difficult part due to its multikey node structure and balancing.

# Session 2
### 11-25-2026 2:31 PM
This session I'm planning on implementing the actual B-Tree structure itself.
Each node is stored in a block.
Each block stores a block id, the parent's block id, the current number of keys, 19 keys, 19 values, and 20 pointers to children.
8 byte big endian integers are used to store everything.

I'll implement the search algorithm to start at the root id which I can get from the header.
It'll read that node and attempt to search for the key in it.
If the key is not found, the search function will be directed to the child pointer that falls in range of the key.

If the child pointer is 0, that means the child is a leaf.
If the parent id is 0, that means the node is the root.
I haven't figured out what I'm going to do for when the search reaches a 0 pointer.
I imagine this will be the most challenging part.

I also want to implement a read function for the nodes themselves to allow the search algorithm to sift through the nodes easier.
I figure I might as well add the write algorithm while I'm at it since I will need some sort of way to fill the tree for a test.

### 11-25-2026 6:52 PM
I have finished everything for this session.
The first thing I implemented was the node structure which ended up being easier than I expected.
The trickiest part for me was understanding how to read and write the node.
I started by writing the block id, parent id, and number of keys first then used loops to add the keys, values, and child pointers.
It seemed odd to write all the data to a single variable at first.
I originally had multiple data variables that I was going to combine at the end of the function.
I got confused having so many of the same variable so I decided just to concatenate to a single variable.
The read_node function ended up being tricky because I had to calculate the offset for each element of the node.
Writing it out on a piece of paper helped me a lot.

I wrote some validation functions such as open_idx and check_key.
This is to ensure that a correct index file is being opened and an unsigned integer is being used as the search key.
Several other functions include validation. 
For instance, search utilizes both open_idx and check_key before it searches the tree.
All of these are to prevent the user from sending an out of bound command.

Turns out reaching a child pointer of 0 was a simple solution.
You just stop the search.
This is because when the search reaches 0, either the tree is empty or you have encountered a leaf.
Either case means the key hasn't been found.

I wrote a script to test it although it's very awkward since I'm only using write_node instead of insert.
I basically have to give it a premade tree from scratch.
I created a 2 level B-Tree then conducted a search for a key in the root, a key in each child, a key not in the tree, an invalid key, an invalid file, and an empty tree.
The correct keys/values and errors were given so everything works as intended.

Next session, I'm going to start implementing insert.
I think I'll keep it simple and avoid splitting for now.
Insertion alone should be enough work for a single session.

# Session 3
### 12-2-2026 1:32 PM
This session, I'll implement insertion without splitting for now.
Insert has 2 cases to handle without splitting.

#### Case 1:
The root id is 0 when the tree is empty, so I'll follow these steps:
1. Put the first node in block 1
2. Add the key and value to it
3. Update the header's root id to 1
4. Update the next block id to 2

#### Case 2:
If the root has room, I'll follow these steps:
1. Read the root
2. Find the correct sorted area for the key and value and place them there
3. Write the updated information back to the root

The tree will be at most one node, so I don't have to worry about child pointers for now.
In the case that the node has 19 keys, I'll print an error.
I'll replace this error with splitting later on.

I'm not sure what I'll do if a key already exists yet.
I assume I will just overwrite the matching key with the new value.
Keeping the header in sync, I imagine, will be the most difficult part.

I'll test the insert command by randomly inserting keys then searching for each of them.
I'll also insert 19 keys to ensure the 20th returns an error.

### 12-2-2026 3:25 PM
Everything planned for the session was finished.
Insertion without splitting works. 
This means the tree is still only the root node.

Insertion with an empty tree creates a new node in the next free block then updates the header's root id and next block id.
If the root exists, the insert function iterates through the node to find the correct position.
Before inserting, it performs two checks.
First, it checks to see if the key already exists.
If the key does exist, it overwrites that key's corresponding value with the new value.
The next check ensures that the node is not full.
If the node already has 19 keys, it will kill the program and print an error.
If the function passes those two checks, it will insert in the correct sorted position.

I ran into a small error.
When implementing the error message for a full node, I accidentally wrote a second "ERROR:" at the beginning, forgetting that my kill function already contained it.
It didn't affect performance and was a relatively easy fix.

I tested by inserting keys in a random order then searching for them, then checking the file size and the header.
After that, I tested insertions for duplicate keys, bad inputs, and a full node.
Everything works as intended.

Next session, I want to implement insertion with splitting.
I expect this to be even more difficult than session 2.
Turning 1 node into multiple I feel will get messy fast, especially when ensuring the header and pointers are correct.

# Session 4
### 12-2-2026 4:00 PM
This session I am going to work on node splitting.
Right now the code prints an error when a node has 19 keys.
I'll need to replace that error logic so a full node splits on insert.

When a node reaches capacity, its middle (10th) key will move up to the parent.
The 9 keys before it go in the left node.
The 9 keys after it and the matching child pointers go in a new node in the next free block.
If the root is full, it will create a new root with the middle key and update the header's root id.
The next block id must be incremented for every new node after a split.
If the children of an internal node move to a new node after a split, their parent id should be updated.

I plan to have the nodes split while traversing the tree for the insertion position.
That way I only need the parent, the node being split, and the new node in memory. 
This matches the requirement of only 3 nodes being allowed in memory at once.
Similar to search, insert will need to follow child pointers down to a leaf.
Lastly, duplicate keys will need to be checked at each node.

I'll first test the code by inserting a large amount of keys in ascending order, then descending order.
Then I'll test by inserting in random order.
I'll perform a search for each order to ensure the keys were inserted correctly.

### 12-2-2026 5:45 PM
I implemented splitting this session.
Node splitting was implemented through split_child and set_parent.
I also rewrote insert_kv.
Insert now traverses the tree down to a leaf and splits any full node along the way.
This way there will always be room for the new key.
A new root is created if the root is full then the header's root id is updated.

The most difficult part for me was making sure the pointers were correct.
When the children move to a new node upon a node split, their parent id must be updated.
Instead of loading the children as nodes into memory, only the parent id is written to the block using set_parent.
This avoids breaking the 3 node rule.

One issue I had was in the parent's child list.
I originally forgot to remove an extra empty slot after inserting a pointer which left 21 pointers in memory instead of 20.

I inserted 1000 keys in ascending, descending, and random order then searched for every key and verified the tree structure as a test.
The first test I ran failed due to forgetting to call set_parent for moved children which caused the parent_ids to be wrong.
When I went back to check the code, I realized that set_parent was written but never called.
After that was fixed, everything worked.

I'm going to finish next session by implementing load, print, and extract.
I'm not sure how I'll print yet but I'd imagine I would just print each key and value in key order.

# Session 5
### 12-2-2026 6:09 PM
This session, I'm going to finish up the project.
I'm going to work on the final 3 commands: load, print, and extract.

Every key and value must be in order for print and extract.
I'll write a traversal function that both functions can use.
The print format is not really stated.
I think I'll just print each pair on its own line in key order like how I mentioned at the end of session 4.

Extract outputs to a csv so I'll write to that in the same order.
To follow the guidelines, I'll have it print an error and kill the program if the csv file already exists, leaving it unmodified.

Lastly, load will read each key, value pair from a csv file and insert them into an index file. 
I'll have it print an error and kill the program if the csv file does not exist.
Each line will be validated to prevent a bad line from causing the program to crash.

I'm not sure how I'll be able to maintain the 3 node rule during the traversal.
The rule could be broken since one node will be held at each recursive step.

I'll test by loading a large amount of keys into a csv file.
I'll print and extract them then check if the print and extract results match.
After that's done, I'll finish up the devlog and the readme file, zip up the file, and make sure everything is committed.

### 12-2-2026 11:21 PM
I finished load, print, and extract.
I also created a new function called traverse_tree which traverses the tree in key order.
The hardest part was figuring out how to only keep one node in memory the whole time.
I solved this by only keeping one node variable that gets replaced each time a node is read from the file.
There was a moment where insert_kv held 4 nodes.
This was because root and new_node both stayed in memory.
I set both to None to fix it.

I created a 1,000 key csv file and loaded it, then ran the print and extract commands as a test.
In addition, I inserted 5,000 keys in ascending, descending and random order making a tree with a depth of 4.
Everything was in the correct order in the end.

This project was beneficial for me in understanding the B-Tree as a data structure.
In past classes, we spent most of the time learning how they operate, but not really how they can be used in a practical sense.
Not only was this a good refresher for me, but I also got to learn how they can be used in Operating Systems.