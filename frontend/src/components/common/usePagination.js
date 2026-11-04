import { useEffect, useMemo, useState } from "react";

// Keep list screens predictable and interview-demo friendly: ten records per page.
export const PAGE_SIZE = 10;

export function useClientPagination(items = [], pageSize = PAGE_SIZE) {
  const [page, setPage] = useState(1);
  const safePageSize = Math.max(1, pageSize);
  const totalPages = Math.max(1, Math.ceil(items.length / safePageSize));

  useEffect(() => {
    setPage((currentPage) => Math.min(currentPage, totalPages));
  }, [totalPages]);

  const paginatedItems = useMemo(() => {
    const start = (page - 1) * safePageSize;
    return items.slice(start, start + safePageSize);
  }, [items, page, safePageSize]);

  return {
    page,
    setPage,
    totalPages,
    paginatedItems,
    startIndex: items.length ? (page - 1) * safePageSize + 1 : 0,
    endIndex: Math.min(page * safePageSize, items.length),
  };
}
