import Search from "./Search"

export const Toolbar = () => <div
  className="h-12 shadow-sm dark:bg-dark-secondary dark:shadow-2xs dark:shadow-gray-500">
  <div
    className="inline-flex h-full w-full items-center justify-between pr-20 pl-12">
    <Search/>
  </div>
</div>
