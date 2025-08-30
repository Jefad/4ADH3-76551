import asyncio
from typing import (Any,
                    Dict,
                    List,
                    Literal,
                    Optional,
                    Tuple,
                    Type,
                    Union)

from fastapi import (HTTPException,
                     status)
from sqlalchemy import (and_,
                        asc,
                        desc,
                        insert,
                        select,
                        update)
from sqlalchemy.exc import (DataError,
                            IntegrityError,
                            MultipleResultsFound,
                            NoResultFound,
                            OperationalError,
                            ProgrammingError,
                            SQLAlchemyError)
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Base


class DataBaseService:
    def __init__(self,
                 data_model: Type[Base],
                 session: AsyncSession):
        self.data_model = data_model
        self.session = session


    # Define a dictionary to map operators to their corresponding SQLAlchemy operations
    OPERATOR_MAP = {
        "eq": lambda col, val: col == val,
        "ne": lambda col, val: col != val,
        "gt": lambda col, val: col > val,
        "lt": lambda col, val: col < val,
        "ge": lambda col, val: col >= val,
        "le": lambda col, val: col <= val,
        "like": lambda col, val: col.like(val),
        "in": lambda col, val: col.in_(val),
        "not_in": lambda col, val: ~col.in_(val),
    }

    # Define a dictionary to map fetching methods to their corresponding SQLAlchemy operations
    FETCH_METHOD_MAP = {
        "fetchall": lambda scal: scal.fetchall(),
        "one": lambda scal: scal.one(),
        "one_or_none": lambda scal: scal.one_or_none(),
    }


    async def write(self,
                    values: Union[Dict, List[Dict]],
                    operation: Literal["insert", "update"] = "insert",
                    filters: Optional[dict] = None,
                    orm_mode: bool = True,
                    fetch_method: Literal["fetchall", "one"] = "one") -> Union[Base, Dict]:
        """
        Flushes & refreshes the given data_model in the DB,
        handling SQLAlchemy exceptions with appropriate HTTP errors.
        """
        try:
            if orm_mode:
                if operation == "update":
                    records = await self.read(filters=filters, fetch_method=fetch_method)
                    records = records if isinstance(records, list) else [records]

                    for record in records:
                        for field, value in values.items():
                            setattr(record, field, value)
                else:
                    value_list = values if isinstance(values, list) else [values]
                    records = [self.data_model(**value) for value in value_list]
                    self.session.add_all(records)

                await self.session.flush()
                await asyncio.gather(*(self.session.refresh(record) for record in records))

                return records if len(records) > 1 else records[0]
            else:
                if operation == "update":
                    query = (
                        self.__filter(update(self.data_model), filters)
                        .values(**values)
                        .execution_options(synchronize_session="fetch")
                    )
                else:
                    if isinstance(values, list):
                        query = insert(self.data_model).values(values)
                    else:
                        query = insert(self.data_model).values(**values)

                await self.session.execute(query)

                return {"message": f"{operation.capitalize()} operation completed successfully."}
        except IntegrityError:
            # Handle integrity errors
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Database integrity error: Duplicate entry or constraint violation.")
        except DataError:
            # Handle data errors
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid data provided.")
        except OperationalError:
            # Handle operational errors
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database operation failed due to connection issues.")
        except ProgrammingError:
            # Handle programming errors
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while processing your request.")
        except SQLAlchemyError:
            # Handle all other SQLAlchemy errors
            await self.session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected database error occurred.")


    async def read(self,
                   filters: Optional[dict] = None,
                   sorting: Optional[dict] = None,
                   limit: Optional[int] = None,
                   join_params: Optional[Tuple[Type[Base], str, str]] = None,
                   join_cols: Optional[Tuple[List[str], List[str]]] = None,
                   offset: int = 0,
                   fetch_method: Literal["fetchall", "one", "one_or_none"] = "fetchall") \
            -> Union[Base, List[Base], None]:
        """
        Builds and executes a SELECT query on `data_model`, with optional:
          - filters,
          - sorting,
          - limit,
          - joins (outer),
          - pagination,
          - fetch‐method (fetchall, one, one_or_none).
        """
        try:
            # Initialize the query
            query = select(self.data_model)

            # Apply a left join between two tables
            if join_params:
                if join_cols is None:
                    raise ValueError("No columns are provided for selection in join mode.")

                join_model, left_col, right_col = join_params

                left_attrs = [getattr(self.data_model, col) for col in join_cols[0]]
                right_attrs = [getattr(join_model, col) for col in join_cols[1]]

                query = select(*left_attrs, *right_attrs)

                left_column = getattr(self.data_model, left_col, None)
                right_column = getattr(join_model, right_col, None)

                if not left_column or not right_column:
                    raise ValueError(f"Invalid join columns: {left_col}, {right_col}")

                query = query.join(join_model, left_column == right_column, isouter=True)  # Left join

            # Build the filter conditions if filters are provided
            if filters is not None:
                query = self.__filter(query, filters)

            # Apply sorting if sorting is provided
            if sorting is not None:
                query = self.__sort(query, sorting)

            # Apply pagination
            if limit is not None:
                query = query.limit(limit).offset(offset)

            # Execute the query and get scalar result
            fetch_data = await self.session.execute(query)
            if join_params is None:
                scalar_result = fetch_data.scalars()
            else:
                scalar_result = fetch_data.mappings()

            # Fetch rows from the scalars result
            if fetch_method not in self.FETCH_METHOD_MAP:
                raise ValueError(f"Unsupported fetch method: {fetch_method}")
            result = self.FETCH_METHOD_MAP[fetch_method](scalar_result)

            return result
        except NoResultFound:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail="No result found.")
        except MultipleResultsFound:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail="Multiple results found.")
        except SQLAlchemyError:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                                detail="An unexpected database error occurred.")


    def __filter(self,
                 query: Any,
                 filters: dict) -> Any:
        filter_conditions = []
        for column, conditions in filters.items():
            column_attribute = getattr(self.data_model, column)
            for operator, value in conditions.items():
                if operator not in self.OPERATOR_MAP:
                    raise ValueError(f"Unsupported operator: {operator}")
                    # Use the operator map to get the corresponding SQLAlchemy operation
                condition = self.OPERATOR_MAP[operator](column_attribute, value)
                filter_conditions.append(condition)

        # Combine filter conditions using AND
        combined_filter = and_(*filter_conditions)

        # Build the query
        query = query.where(combined_filter)

        return query


    def __sort(self,
               query: Any,
               sorting: dict) -> Any:
        for column, direction in sorting.items():
            column_attribute = getattr(self.data_model, column)
            if direction == "asc":
                query = query.order_by(asc(column_attribute))
            elif direction == "desc":
                query = query.order_by(desc(column_attribute))
            else:
                raise ValueError(f"Unsupported sorting direction: {direction}")

        return query
