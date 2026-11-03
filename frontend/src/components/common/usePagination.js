import { useEffect, useMemo, useState } from "react";

export const PAGE_SIZE = 10;

export function useClientPagination(items = [], pageSize = PAGE_SIZE) {
  const [page, setPage] = useState(1);
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));

  useEffect(() => {
    setPage((currentPage) => Math.min(currentPage, totalPages));
  }, [totalPages]);

  const paginatedItems = useMemo(() => {
    const start = (page - 1) * pageSize;
    return items.slice(start, start + pageSize);
  }, [items, page, pageSize]);

  return {
    page,
    setPage,
    totalPages,
    paginatedItems,
    startIndex: items.length ? (page - 1) * pageSize + 1 : 0,
    endIndex: Math.min(page * pageSize, items.length),
  };
}
