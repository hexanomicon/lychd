"""Host operating system conventions and filesystem operations.

`constants` defines paths shared across platforms, and `paths.get_paths`
resolves the current user's application directories.
`layout.LayoutService.desired` lists the folders an installation needs under those directories.
`browse.list_folder` lists the files and directories visible to this process.
`file_access` handles verified reads and replacements for approved regular files.
`processes` runs trusted native commands and manages their process groups.
"""
