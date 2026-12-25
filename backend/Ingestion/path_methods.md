  Expression	                 Purpose
file_path.exists()	     Does this path exist?
file_path.is_file() 	 Is it a file?
file_path.is_dir()	     Is it a directory?
file_path.resolve()	     Resolve it to an absolute path
file_path.read_text()	 Read file content as text
file_path.read_bytes()	 Read file content as bytes
Path.cwd()	             Get the current working directory


1. Why do we need it?
Remember our previous experiment? Our loader returned 12 fields, but our Pydantic model retained only two.

Imagine accidentally losing source_url during validation. Our retrieval system might still work, but we would lose citation information.

We need control over how Pydantic handles unexpected fields.

This is where ConfigDict comes into the picture. It allows us to configure the behavior of a Pydantic model.

2. Understanding extra
Pydantic provides three options for handling additional fields.
Configuration	                         Behavior
"extra=""ignore"""	      Silently discards undeclared fields. Default behavior.
"extra=""allow"""	        Retains undeclared fields.
"extra=""forbid"""	      Raises a validation error for undeclared fields.